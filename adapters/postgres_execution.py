from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import timedelta
from typing import cast
from uuid import UUID, uuid4

from asyncpg import Connection, Pool

from adapters.postgres_budget import confirm, expose
from adapters.postgres_common import (
    PAUSE_LOCK,
    POLICY_LOCK,
    TASK_LOCK,
    lock,
    paused,
    policy_version,
    shared,
)
from core.budget import InsufficientBudget
from core.data import Conflict, Document, canonical, sha256
from core.permissions import Permissions
from interfaces.ports import BalaClient, Effect


class Fenced(Conflict):
    """El intento ya no está autorizado a escribir."""


@dataclass(frozen=True)
class Lease:
    task_id: UUID
    attempt_id: UUID
    worker: str
    fence: int


@dataclass(frozen=True)
class Dispatch:
    effect: Effect
    created: bool
    receipt: Document | None


async def _valid(conn: Connection, lease: Lease) -> None:
    row = await conn.fetchrow(
        """SELECT fence,attempt_id,worker,lease_until>clock_timestamp() AS live
           FROM nucleo_lab.task_attempts WHERE task_id=$1 ORDER BY fence DESC LIMIT 1""",
        lease.task_id,
    )
    if (
        row is None
        or not row["live"]
        or (row["fence"], row["attempt_id"], row["worker"])
        != (
            lease.fence,
            lease.attempt_id,
            lease.worker,
        )
    ):
        raise Fenced("El fence no corresponde al lease vigente")


class PostgresPolicy:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def authorize(self, action_id: UUID, version: int, payload_hash: str) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, POLICY_LOCK)
            if version != await policy_version(conn):
                raise PermissionError("Política desactualizada")
            bound = await conn.fetchval(
                "SELECT payload_hash FROM nucleo_lab.actions WHERE action_id=$1",
                action_id,
            )
            if bound != payload_hash:
                raise PermissionError("La acción no coincide con el hash autorizado")
            await conn.execute(
                """INSERT INTO nucleo_lab.authorizations (action_id,policy_version,payload_hash)
                   VALUES ($1,$2,$3) ON CONFLICT DO NOTHING""",
                action_id,
                version,
                payload_hash,
            )


class PostgresExecution:
    def __init__(self, pool: Pool, permissions: Permissions) -> None:
        self.pool = pool
        self.permissions = permissions

    async def acquire(
        self,
        task_id: UUID,
        worker: str,
        ttl: timedelta,
        *,
        reconcile: bool = False,
    ) -> Lease:
        if not worker or ttl <= timedelta():
            raise ValueError("El lease requiere worker y TTL positivo")
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            task_state = await conn.fetchval(
                "SELECT estado FROM nucleo_lab.tasks WHERE task_id=$1",
                task_id,
            )
            allowed = {"RUNNING", "RECONCILING", "BLOCKED"} if reconcile else {"RUNNING"}
            if task_state not in allowed or (not reconcile and await paused(conn)):
                raise Fenced("La tarea no admite este lease")
            last = await conn.fetchrow(
                """SELECT fence,lease_until>clock_timestamp() AS live
                   FROM nucleo_lab.task_attempts WHERE task_id=$1 ORDER BY fence DESC LIMIT 1""",
                task_id,
            )
            if last is not None and last["live"]:
                raise Fenced("Ya existe un lease vigente")
            fence = 1 if last is None else last["fence"] + 1
            lease = Lease(task_id, uuid4(), worker, fence)
            await conn.execute(
                """INSERT INTO nucleo_lab.task_attempts
                   (task_id,fence,attempt_id,worker,lease_until)
                   VALUES ($1,$2,$3,$4,clock_timestamp()+$5::interval)""",
                task_id,
                fence,
                lease.attempt_id,
                worker,
                ttl,
            )
            return lease

    async def renew(self, lease: Lease, ttl: timedelta) -> None:
        if ttl <= timedelta():
            raise ValueError("TTL debe ser positivo")
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            # La condición de tiempo se repite para cubrir una expiración en el propio UPDATE.
            applied = await conn.fetchval(
                """UPDATE nucleo_lab.task_attempts SET lease_until=clock_timestamp()+$3::interval
                   WHERE task_id=$1 AND fence=$2 AND lease_until>clock_timestamp()
                   RETURNING fence""",
                lease.task_id,
                lease.fence,
                ttl,
            )
            if applied is None:
                raise Fenced("El lease venció antes de renovarse")

    async def claim(self, lease: Lease, action_id: UUID, payload: Document) -> Dispatch:
        digest = sha256(canonical(payload))
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT a.*, t.estado AS task_state, t.mandate_version, t.policy_version AS task_policy,
                          c.enabled
                   FROM nucleo_lab.actions a JOIN nucleo_lab.tasks t USING (task_id)
                   JOIN nucleo_lab.capability_registry c USING (capability)
                   WHERE a.action_id=$1 AND a.task_id=$2""",
                action_id,
                lease.task_id,
            )
            if row is None or digest != row["payload_hash"]:
                raise PermissionError("Acción o payload sin autorización")
            prior = await self._read_receipt(conn, action_id)
            if prior is not None:
                effect = Effect(
                    action_id,
                    row["effect_key"],
                    prior["fence"],
                    prior["policy_version"],
                    payload,
                    digest,
                )
                return Dispatch(effect, False, self._body(prior["receipt"]))
            version = await policy_version(conn)
            if row["task_state"] != "RUNNING" or await paused(conn):
                raise PermissionError("La tarea o el mandato no permiten despachar")
            if (
                not row["enabled"]
                or (row["approval_id"] is not None and (
                    row["estado"] != "AUTHORIZED"
                    or row["mandate_version"] != await conn.fetchval(
                        "SELECT max(version) FROM nucleo_lab.mandates"
                    )
                    or row["task_policy"] != version
                ))
                or version != self.permissions.version
                or not self.permissions.allows(row["capability"], "executor")
                or not await conn.fetchval(
                    """SELECT 1 FROM nucleo_lab.authorizations
                       WHERE action_id=$1 AND policy_version=$2 AND payload_hash=$3""",
                    action_id,
                    version,
                    digest,
                )
            ):
                raise PermissionError("La autorización no corresponde a la política activa")

            if row["cost_ceiling"]:
                entry = await self._reservation(conn, action_id, lease.task_id, row["cost_ceiling"])
                await expose(conn, entry)
            await _valid(conn, lease)
            await conn.execute(
                """INSERT INTO nucleo_lab.effect_receipts
                   (effect_key,action_id,fence,policy_version,status) VALUES ($1,$2,$3,$4,'UNKNOWN')""",
                row["effect_key"],
                action_id,
                lease.fence,
                version,
            )
            return Dispatch(
                Effect(action_id, row["effect_key"], lease.fence, version, payload, digest),
                True,
                None,
            )

    async def lookup(self, lease: Lease, action_id: UUID, payload: Document) -> Dispatch:
        digest = sha256(canonical(payload))
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT e.*,a.payload_hash FROM nucleo_lab.effect_receipts e
                   JOIN nucleo_lab.actions a USING (action_id)
                   WHERE a.action_id=$1 AND a.task_id=$2""",
                action_id,
                lease.task_id,
            )
            if row is None or row["payload_hash"] != digest:
                raise Conflict("El efecto no existe o el payload no coincide")
            effect = Effect(
                action_id, row["effect_key"], row["fence"], row["policy_version"], payload, digest
            )
            return Dispatch(effect, False, self._body(row["receipt"]))

    async def settle(self, lease: Lease, effect: Effect, receipt: Document) -> Document:
        if receipt.get("status") != "CONFIRMED" or (
            receipt.get("effect_key"),
            receipt.get("payload_hash"),
        ) != (effect.effect_key, effect.payload_hash):
            raise Conflict("Acuse no vinculante: el efecto conserva UNKNOWN")
        actual = receipt.get("cost_minor")
        if type(actual) is not int or actual < 0:
            raise Conflict("El recibo debe indicar el costo real en centavos")
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT e.*,a.cost_ceiling,a.payload_hash FROM nucleo_lab.effect_receipts e
                   JOIN nucleo_lab.actions a USING (action_id)
                   WHERE e.effect_key=$1 AND a.action_id=$2 AND a.task_id=$3""",
                effect.effect_key,
                effect.action_id,
                lease.task_id,
            )
            if row is None or (row["fence"], row["policy_version"], row["payload_hash"]) != (
                effect.fence,
                effect.policy_version,
                effect.payload_hash,
            ):
                raise Conflict("Recibo sin despacho correspondiente")
            existing = self._body(row["receipt"])
            if existing is not None:
                if canonical(existing) != canonical(receipt):
                    raise Conflict("Acuse distinto para el mismo efecto")
                return existing
            if actual > row["cost_ceiling"]:
                raise InsufficientBudget("Costo real mayor que el autorizado")
            if row["cost_ceiling"]:
                reservation = await self._reservation(
                    conn, effect.action_id, lease.task_id, row["cost_ceiling"]
                )
                await confirm(conn, reservation, actual, from_receipt=True)
            await _valid(conn, lease)
            await conn.execute(
                """UPDATE nucleo_lab.effect_receipts SET status='CONFIRMED',receipt=$2::jsonb
                   WHERE effect_key=$1""",
                effect.effect_key,
                canonical(receipt),
            )
            return receipt

    @staticmethod
    async def _reservation(conn: Connection, action_id: UUID, task_id: UUID, cost: int) -> UUID:
        row = await conn.fetchrow(
            "SELECT reservation_id,task_id,amount FROM nucleo_lab.budget_entries WHERE action_id=$1",
            action_id,
        )
        if row is None or (row["task_id"], row["amount"]) != (task_id, cost):
            raise InsufficientBudget("El efecto carece de retención vinculada")
        return cast(UUID, row["reservation_id"])

    @staticmethod
    async def _read_receipt(conn: Connection, action_id: UUID) -> Document | None:
        row = await conn.fetchrow(
            "SELECT fence,policy_version,receipt FROM nucleo_lab.effect_receipts WHERE action_id=$1",
            action_id,
        )
        return None if row is None else dict(row)

    @staticmethod
    def _body(encoded: str | None) -> Document | None:
        return None if encoded is None else cast(Document, json.loads(encoded))


class Dispatcher:
    def __init__(self, store: PostgresExecution, bala: BalaClient) -> None:
        self.store = store
        self.bala = bala

    async def dispatch(
        self,
        lease: Lease,
        action_id: UUID,
        payload: Document,
    ) -> Document | None:
        first = await self.store.claim(lease, action_id, payload)
        if not first.created:
            return first.receipt
        # UNKNOWN ya está confirmado en PostgreSQL. El contrato de Bala debe validar
        # fence y versión al aplicar el efecto, incluso si cambian después del commit.
        receipt = await self.bala.execute(first.effect)
        return None if receipt is None else await self.store.settle(lease, first.effect, receipt)

    async def reconcile(
        self,
        lease: Lease,
        action_id: UUID,
        payload: Document,
    ) -> Document | None:
        found = await self.store.lookup(lease, action_id, payload)
        if found.receipt is not None:
            return found.receipt
        receipt = await self.bala.receipt(found.effect)
        return None if receipt is None else await self.store.settle(lease, found.effect, receipt)
