from __future__ import annotations

from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from asyncpg import Connection, Pool

from adapters.postgres_common import (
    EVENT_LOCK,
    PAUSE_LOCK,
    POLICY_LOCK,
    TASK_LOCK,
    exclusive,
    lock,
    paused,
    policy_version,
    shared,
)
from adapters.postgres_log import append_in
from core.approval import TTL, ApprovalState
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot, Transition, TransitionTable, transition
from core.permissions import Permissions, Principal
from core.reservas import ReservaTipo
from interfaces.ports import Submission
from validators.schema import Schema202012

CAS = """
UPDATE nucleo_lab.tasks t
SET estado=$4, state_version=t.state_version+1, reason_code=$5, reason=$6
WHERE t.task_id=$1 AND t.estado=$2 AND t.state_version=$3
  AND ($7::uuid IS NULL OR t.project_id=$7)
  AND ($8::integer IS NULL OR t.mandate_version=$8)
  AND ($4 <> 'ACCEPTED' OR (
    EXISTS (SELECT FROM nucleo_lab.objective_coverage c WHERE c.task_id=$1 AND c.required)
    AND EXISTS (
        SELECT FROM nucleo_lab.verification_runs v
        WHERE v.task_id=$1 AND v.state_version=$3 AND v.verdict='PASS'
          AND NOT EXISTS (
              SELECT FROM nucleo_lab.objective_coverage c WHERE c.task_id=$1 AND c.required
                AND (v.criteria -> c.criterion_id) IS DISTINCT FROM 'true'::jsonb
          )
    )
    AND NOT EXISTS (
        SELECT FROM nucleo_lab.actions a JOIN nucleo_lab.effect_receipts e USING (action_id)
        WHERE a.task_id=$1 AND e.status='UNKNOWN'
    )
  ))
RETURNING t.state_version
"""


async def _cas(
    conn: Connection,
    change: Transition,
    project_id: UUID | None = None,
    mandate_version: int | None = None,
) -> bool:
    version = await conn.fetchval(
        CAS,
        change.task_id,
        change.current.state.value,
        change.current.version,
        change.target.value,
        change.reason_code,
        change.reason,
        project_id,
        mandate_version,
    )
    return version is not None


class PostgresStore:
    def __init__(self, pool: Pool, allowed: TransitionTable, schema: Schema202012) -> None:
        self.pool = pool
        self.allowed = allowed
        self.schema = schema

    async def get(self, task_id: UUID) -> StateSnapshot | None:
        row = await self.pool.fetchrow(
            "SELECT estado,state_version FROM nucleo_lab.tasks WHERE task_id=$1",
            task_id,
        )
        return None if row is None else StateSnapshot(State(row["estado"]), row["state_version"])

    async def transition(
        self,
        task_id: UUID,
        from_state: StateSnapshot,
        to_state: State,
        reason_code: str,
        reason: str,
    ) -> bool:
        change = transition(
            task_id, from_state, to_state, reason_code, reason, allowed=self.allowed
        )
        if change is None:
            return False
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            if await paused(conn):
                return False
            changed = await _cas(conn, change)
            if changed:
                await append_in(
                    conn,
                    {
                        "type": "task.state_changed",
                        "task_id": str(task_id),
                        "to": change.target.value,
                        "state_version": change.current.version + 1,
                        "reason_code": change.reason_code,
                    },
                )
            return changed

    async def consume_state_event(
        self,
        event: Document,
        principal: Principal,
        permissions: Permissions,
    ) -> bool:
        self.schema.validate(event)
        permissions.require_event(principal, event)
        if event["event_type"] != "task.state_changed" or event["aggregate_type"] != "task":
            raise ValueError("Se requiere task.state_changed sobre una tarea")
        if event["task_id"] is None or UUID(event["task_id"]) != UUID(event["aggregate_id"]):
            raise ValueError("Agregado inconsistente")
        # TODO(v0.5): contrastar este payload de laboratorio y la versión con el contrato de Bala.
        event_id, task_id = UUID(event["event_id"]), UUID(event["task_id"])
        body = event["payload"]
        for field in ("from_state", "to_state", "reason_code", "reason"):
            if type(body.get(field)) is not str:
                raise ValueError(f"Falta el campo de transición {field}")
        change = transition(
            task_id,
            StateSnapshot(State(body["from_state"]), event["aggregate_version"] - 1),
            State(body["to_state"]),
            body["reason_code"],
            body["reason"],
            allowed=self.allowed,
        )
        digest = sha256(canonical(event))
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await lock(conn, EVENT_LOCK, event_id)
            row = await conn.fetchrow(
                "SELECT payload_hash,applied FROM nucleo_lab.event_inbox WHERE event_id=$1",
                event_id,
            )
            if row is not None:
                if row["payload_hash"] != digest:
                    raise Conflict("event_id con payload distinto")
                return row["applied"] is True
            await lock(conn, TASK_LOCK, task_id)
            applied = (
                change is not None
                and not await paused(conn)
                and event["policy_version"] == await policy_version(conn)
                and await _cas(conn, change, UUID(event["project_id"]), event["mandate_version"])
            )
            await conn.execute(
                "INSERT INTO nucleo_lab.event_inbox (event_id,payload_hash,applied) VALUES ($1,$2,$3)",
                event_id,
                digest,
                applied,
            )
            if applied:
                await append_in(
                    conn,
                    {
                        "type": "task.state_changed",
                        "event_id": str(event_id),
                        "task_id": str(task_id),
                    },
                )
            return applied

    async def submit(self, request: Document, reservation: ReservaTipo) -> Submission:
        event = request["event"]
        task_id = UUID(event["task_id"])
        project_id, source_id = UUID(event["project_id"]), UUID(event["event_id"])
        approval_id = uuid5(NAMESPACE_URL, f"contexto-ii:approval:{task_id}")
        content = canonical(request)
        digest = sha256(content)
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await conn.execute("SELECT nucleo_lab.lock_human_clock()")
            await lock(conn, TASK_LOCK, task_id)
            existing = await self._existing(conn, task_id, approval_id, digest)
            if existing is not None:
                return existing
            if await paused(conn):
                raise Conflict("Mandato en pausa")
            if event["policy_version"] != await policy_version(conn):
                raise Conflict("Versión de política desactualizada")
            active_mandate = await conn.fetchval("SELECT max(version) FROM nucleo_lab.mandates")
            if event["mandate_version"] != active_mandate:
                raise Conflict("Versión de mandato desactualizada")
            if not await conn.fetchval("SELECT 1 FROM nucleo_lab.projects WHERE id=$1", project_id):
                raise Conflict("Proyecto desconocido")
            if reservation is ReservaTipo.NINGUNA:
                await self._create_task(conn, event, task_id, project_id, digest)
                result_id = task_id
            else:
                now = datetime.now(UTC)
                expires = now + TTL[reservation]
                await conn.execute(
                    """INSERT INTO nucleo_lab.approval_requests
                       (approval_id,decision_id,project_id,reservation_type,payload,payload_hash,
                        estado,expires_at) VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7,$8)""",
                    approval_id,
                    task_id,
                    project_id,
                    reservation.value,
                    content,
                    digest,
                    ApprovalState.PENDING.value,
                    expires,
                )
                # TODO(v0.5): contrastar el payload de approval.requested antes de publicarlo.
                event = {
                    **event,
                    "event_id": str(
                        uuid5(NAMESPACE_URL, f"contexto-ii:approval-event:{source_id}")
                    ),
                    "event_type": "approval.requested",
                    "occurred_at": now.isoformat(),
                    "causation_id": str(source_id),
                    "aggregate_type": "approval",
                    "aggregate_id": str(approval_id),
                    "task_id": None,
                    "payload": {
                        "approval_id": str(approval_id),
                        "decision_id": str(task_id),
                        "reservation_type": reservation.value,
                        "payload_hash": digest,
                        "expires_at": expires.isoformat(),
                    },
                }
                self.schema.validate(event)
                result_id = approval_id
            await conn.execute(
                """INSERT INTO nucleo_lab.event_outbox (event_id,source_id,body)
                   VALUES ($1,$2,$3::jsonb)""",
                UUID(event["event_id"]),
                source_id,
                canonical(event),
            )
            await append_in(
                conn,
                {
                    "type": event["event_type"],
                    "event_id": event["event_id"],
                    "task_id": str(task_id),
                    "payload_hash": digest,
                },
            )
            return Submission(result_id, task_id, reservation)

    async def _existing(
        self,
        conn: Connection,
        task_id: UUID,
        approval_id: UUID,
        digest: str,
    ) -> Submission | None:
        row = await conn.fetchrow(
            "SELECT payload_hash FROM nucleo_lab.tasks WHERE task_id=$1",
            task_id,
        )
        if row is not None:
            if row["payload_hash"] != digest:
                raise Conflict("task_id con payload distinto")
            return Submission(task_id, task_id, ReservaTipo.NINGUNA)
        row = await conn.fetchrow(
            "SELECT payload_hash,reservation_type FROM nucleo_lab.approval_requests "
            "WHERE approval_id=$1",
            approval_id,
        )
        if row is None:
            return None
        if row["payload_hash"] != digest:
            raise Conflict("approval_id con payload distinto")
        return Submission(approval_id, task_id, ReservaTipo(row["reservation_type"]))

    async def _create_task(
        self,
        conn: Connection,
        event: Document,
        task_id: UUID,
        project_id: UUID,
        digest: str,
        initial: State = State.CREATED,
    ) -> None:
        ref = event["payload"]["spec_ref"]
        artifact = UUID(ref["artifact_id"])
        fields = (ref["sha256"], ref["media_type"], ref["size_bytes"])
        await conn.execute(
            """INSERT INTO nucleo_lab.artifact_refs (artifact_id,sha256,media_type,size_bytes)
               VALUES ($1,$2,$3,$4) ON CONFLICT (artifact_id) DO NOTHING""",
            artifact,
            *fields,
        )
        row = await conn.fetchrow(
            "SELECT sha256,media_type,size_bytes FROM nucleo_lab.artifact_refs WHERE artifact_id=$1",
            artifact,
        )
        if row is None or tuple(row) != fields:
            raise Conflict("artifact_id con contenido distinto")
        await conn.execute(
            """INSERT INTO nucleo_lab.tasks
               (task_id,trace_id,project_id,mandate_version,policy_version,spec_ref,estado,payload_hash)
               VALUES ($1,$2,$3,$4,$5,$6,$8,$7)""",
            task_id,
            UUID(event["trace_id"]),
            project_id,
            event["mandate_version"],
            event["policy_version"],
            artifact,
            digest,
            initial.value,
        )

    async def kill_switch(self, value: bool) -> int:
        async with self.pool.acquire() as conn, conn.transaction():
            await exclusive(conn, PAUSE_LOCK)
            await conn.execute("UPDATE nucleo_lab.mandates SET paused=$1", value)
            if not value:
                await append_in(conn, {"type": "mandate.pause", "paused": False})
                return 0
            # Regla explícita del extracto. Las tareas terminales permanecen terminales.
            rows = await conn.fetch(
                """WITH prior AS (
                    SELECT task_id,state_version FROM nucleo_lab.tasks
                    WHERE estado NOT IN ('ACCEPTED','ABANDONED','BLOCKED')
                )
                UPDATE nucleo_lab.tasks t
                SET estado='BLOCKED', state_version=t.state_version+1,
                    reason_code='MANDATE_PAUSED', reason='Mandato en pausa'
                FROM prior p WHERE t.task_id=p.task_id AND t.state_version=p.state_version
                RETURNING t.task_id"""
            )
            await append_in(
                conn, {"type": "mandate.pause", "paused": True, "blocked_tasks": len(rows)}
            )
            return len(rows)

    async def block_unknown(self, task_id: UUID) -> bool:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            row = await conn.fetchrow(
                """SELECT t.estado,t.state_version FROM nucleo_lab.tasks t WHERE t.task_id=$1
                   AND EXISTS (
                       SELECT FROM nucleo_lab.actions a
                       JOIN nucleo_lab.effect_receipts e USING (action_id)
                       WHERE a.task_id=t.task_id AND e.status='UNKNOWN'
                   )""",
                task_id,
            )
            if row is None:
                return False
            snapshot = StateSnapshot(State(row["estado"]), row["state_version"])
            if snapshot.state is State.BLOCKED:
                return True
            for target in (State.RECONCILING, State.BLOCKED):
                if target is snapshot.state:
                    continue
                change = transition(
                    task_id,
                    snapshot,
                    target,
                    "EFFECT_UNKNOWN",
                    "Efecto pendiente de conciliación",
                    allowed=self.allowed,
                )
                if change is None or not await _cas(conn, change):
                    raise Conflict("La FSM no permite bloquear el efecto incierto")
                snapshot = StateSnapshot(target, snapshot.version + 1)
            await append_in(
                conn,
                {
                    "type": "effect.unknown",
                    "task_id": str(task_id),
                    "state_version": snapshot.version,
                },
            )
            return True
