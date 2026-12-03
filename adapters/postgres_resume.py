"""Explicitly opt-in lab resumption; no Bala/tool calls in this module."""
from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from uuid import NAMESPACE_URL, UUID, uuid5

import asyncpg
from asyncpg import Connection, Pool, Record

from adapters.postgres_budget import PostgresBudget
from adapters.postgres_common import PAUSE_LOCK, POLICY_LOCK, TASK_LOCK, lock, paused
from adapters.postgres_common import policy_version, shared
from adapters.postgres_log import append_in
from adapters.postgres_store import PostgresStore, _cas
from config.lab import LAB_TRANSITIONS
from config.policy import load_permissions
from config.settings import Settings
from core.budget import BudgetUnavailable, InsufficientBudget, money
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot, transition
from core.permissions import Permissions
from validators.schema import Schema202012


class PostgresResume:
    def __init__(self, store: PostgresStore, budget: PostgresBudget, permissions: Permissions) -> None:
        self.store, self.budget, self.permissions = store, budget, permissions
        self.pool: Pool = store.pool

    async def resume_next(self) -> bool:
        row = await self.pool.fetchrow(
            """SELECT approval_id FROM nucleo_lab.approval_requests
               WHERE estado='APPROVED'
                 AND NOT nucleo_lab.human_absent()
                 AND NOT (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates)
               ORDER BY resolved_at,approval_id LIMIT 1"""
        )
        if row is None:
            return False
        result = await self.resume(cast(UUID, row["approval_id"]))
        return result not in ("PAUSED", "ABSENT", "NOT_APPROVED")

    async def resume(self, approval_id: UUID, candidate: Document | None = None) -> str:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await conn.execute("SELECT nucleo_lab.lock_human_clock()")
            r = await conn.fetchrow("SELECT * FROM nucleo_lab.lock_resume($1)", approval_id)
            if r is None:
                return "NOT_APPROVED"
            if r["estado"] == "CONSUMED":
                return "CONSUMED"
            if r["estado"] != "APPROVED":
                return "NOT_APPROVED"
            if await paused(conn):
                return "PAUSED"
            if await conn.fetchval("SELECT nucleo_lab.human_absent()"):
                return "ABSENT"
            task_id = cast(UUID, r["decision_id"])
            project_id = cast(UUID, r["project_id"])
            await lock(conn, TASK_LOCK, task_id)
            original = await conn.fetchrow(
                """SELECT o.payload,o.payload_hash,d.payload_hash AS decided_hash,d.decision
                   FROM nucleo_lab.approval_originals o
                   JOIN nucleo_lab.approval_decisions d USING (approval_id)
                   WHERE o.approval_id=$1""", approval_id,
            )
            if original is None:
                await self._invalidate(conn, r, "ORIGINAL_MISSING")
                return "SUPERSEDED"
            request = cast(Document, json.loads(original["payload"]))
            encoded = canonical(request)
            digest = sha256(encoded)
            if digest != original["payload_hash"] or digest != original["decided_hash"]:
                await self._invalidate(conn, r, "ORIGINAL_INTEGRITY")
                return "SUPERSEDED"
            if original["decision"] != "APPROVED":
                await self._invalidate(conn, r, "DECISION_INVALID")
                return "SUPERSEDED"
            event = cast(Document, request["event"])
            self.store.schema.validate(event)
            if UUID(event["task_id"]) != task_id or UUID(event["project_id"]) != project_id:
                await self._invalidate(conn, r, "IDENTITY_MISMATCH")
                return "SUPERSEDED"
            current = await conn.fetchrow(
                "SELECT * FROM nucleo_lab.tasks WHERE task_id=$1", task_id
            )
            if current is None:
                await self.store._create_task(
                    conn, event, task_id, project_id, digest, State.WAITING_APPROVAL
                )
                snapshot = StateSnapshot(State.WAITING_APPROVAL, 1)
            else:
                snapshot = StateSnapshot(State(current["estado"]), current["state_version"])
                if snapshot.state is not State.WAITING_APPROVAL:
                    await self._invalidate(conn, r, "TASK_STATE_CONFLICT")
                    return "SUPERSEDED"
            active_mandate = await conn.fetchval("SELECT max(version) FROM nucleo_lab.mandates")
            active_policy = await policy_version(conn)
            body = event["payload"]
            if (
                digest != r["payload_hash"]
                or canonical(cast(Document, json.loads(r["payload"]))) != encoded
                or (candidate is not None and canonical(candidate) != encoded)
                or event["mandate_version"] != active_mandate
                or event["policy_version"] != active_policy
                or self.permissions.version != active_policy
                or (current is not None and (
                    current["payload_hash"], current["mandate_version"], current["policy_version"],
                    current["project_id"], current["spec_ref"]
                ) != (digest, event["mandate_version"], event["policy_version"],
                      project_id, UUID(body["spec_ref"]["artifact_id"])))
            ):
                return await self._fail(conn, r, snapshot, State.CORRECTING, "APPROVAL_STALE")
            if (
                r["expires_at"] <= await conn.fetchval(
                    "SELECT nucleo_lab.approval_clock($1)", r["created_at"]
                )
                or datetime.fromisoformat(body["deadline"]) <= datetime.now(UTC)
            ):
                return await self._fail(conn, r, snapshot, State.BLOCKED, "APPROVAL_EXPIRED")
            action = body.get("resume_action")
            if not isinstance(action, dict) or action.get("capability") != "lab.record":
                return await self._fail(conn, r, snapshot, State.CORRECTING, "ACTION_NOT_BOUND")
            if (
                not self.permissions.allows("lab.record", "executor")
                or not await conn.fetchval(
                    "SELECT enabled FROM nucleo_lab.capability_registry WHERE capability='lab.record'"
                )
                or not await conn.fetchval(
                    "SELECT status='active' FROM nucleo_lab.projects WHERE id=$1", project_id
                )
                or body["dependency_ids"]
            ):
                return await self._fail(conn, r, snapshot, State.BLOCKED, "POLICY_OR_DEPENDENCY")
            cost = money(body["cost_ceiling"]["minor_units"])
            if body["cost_ceiling"]["currency"] != "MXN":
                return await self._fail(conn, r, snapshot, State.CORRECTING, "CURRENCY_INVALID")
            action_id = uuid5(NAMESPACE_URL, f"contexto-ii:resume:{approval_id}")
            if cost:
                try:
                    async with conn.transaction():
                        await self.budget.reservar(
                            project_id, cost, action_id, task_id=task_id, connection=conn
                        )
                except (InsufficientBudget, BudgetUnavailable):
                    return await self._fail(
                        conn, r, snapshot, State.BLOCKED, "INSUFFICIENT_BUDGET"
                    )
            action_text = canonical(cast(Document, action["payload"]))
            await conn.execute(
                """INSERT INTO nucleo_lab.actions
                   (action_id,task_id,capability,effect_key,cost_ceiling,payload_hash,
                    approval_id,payload) VALUES ($1,$2,'lab.record',$3,$4,$5,$6,$7::jsonb)""",
                action_id, task_id, f"resume:{approval_id}", cost,
                sha256(action_text), approval_id, action_text,
            )
            await self._move(conn, task_id, snapshot, State.READY, "APPROVAL_REVALIDATED")
            await conn.execute(
                "SELECT nucleo_lab.finish_resume($1,$2,$3,$4)",
                approval_id, action_id, encoded, action_text,
            )
            await append_in(conn, {
                "type": "approval.consumed", "approval_id": str(approval_id),
                "task_id": str(task_id), "action_id": str(action_id), "payload_hash": digest,
            })
            return "READY"

    async def _move(
        self, conn: Connection, task_id: UUID, snapshot: StateSnapshot, target: State, reason: str,
    ) -> None:
        change = transition(
            task_id, snapshot, target, reason, reason, allowed=self.store.allowed
        )
        if change is None or not await _cas(conn, change):
            raise Conflict("Transición de reanudación no permitida")

    async def _invalidate(self, conn: Connection, row: Record, reason: str) -> None:
        approval_id = cast(UUID, row["approval_id"])
        await conn.execute("SELECT nucleo_lab.invalidate_resume($1)", approval_id)
        await conn.execute(
            "INSERT INTO nucleo_lab.resume_notices(approval_id,body) VALUES($1,$2)",
            approval_id, f"LAB — solicitud {approval_id}: {reason}. Sin despacho.",
        )
        await append_in(conn, {
            "type": "approval.superseded", "approval_id": str(approval_id), "reason_code": reason,
        })

    async def _fail(
        self, conn: Connection, row: Record, snapshot: StateSnapshot, target: State, reason: str,
    ) -> str:
        task_id = cast(UUID, row["decision_id"])
        await self._move(conn, task_id, snapshot, target, reason)
        await self._invalidate(conn, row, reason)
        await append_in(conn, {
            "type": "task.state_changed", "task_id": str(task_id),
            "to": target.value, "reason_code": reason, "state_version": snapshot.version + 1,
        })
        return target.value


async def run(once: bool) -> None:
    settings = Settings()
    root = Path(__file__).resolve().parent.parent
    schema = Schema202012(root / "schemas/event-bus.schema.json")
    permissions = load_permissions(root / "config/permissions.yaml")
    async with asyncpg.create_pool(settings.pg_url("core"), min_size=1, max_size=4) as pool:
        worker = PostgresResume(PostgresStore(pool, LAB_TRANSITIONS, schema),
                                PostgresBudget(pool), permissions)
        while True:
            worked = await worker.resume_next()
            if once:
                return
            if not worked:
                await asyncio.sleep(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reanudación explícita de laboratorio")
    parser.add_argument("--lab-resume", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not args.lab_resume:
        parser.error("Se requiere --lab-resume; no habilita despacho")
    asyncio.run(run(args.once))
