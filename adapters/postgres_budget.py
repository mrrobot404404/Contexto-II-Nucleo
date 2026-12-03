from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

from asyncpg import Connection, Pool, Record

from adapters.postgres_common import BUDGET_ACTION_LOCK, BUDGET_PROJECT_LOCK, TASK_LOCK, lock
from core.budget import EXPOSURE_LIMIT, Budget, BudgetUnavailable, InsufficientBudget, money
from core.data import Conflict

PERIOD = "date_trunc('month', CURRENT_TIMESTAMP AT TIME ZONE 'America/Mexico_City')::date"


async def _budget(conn: Connection, project_id: UUID, task_id: UUID | None, period: date) -> Budget:
    row = await conn.fetchrow(
        """
        SELECT COALESCE(a.autorizado, (p.autonomous_budget_mxn * 100)::bigint) AS authorized,
               COALESCE(a.confirmado, 0) AS confirmed,
               COALESCE(a.exposicion, 0) AS exposure,
               COALESCE(a.retenciones, 0) AS held,
               (p.autonomous_task_budget_mxn * 100)::bigint AS task_limit,
               (SELECT COALESCE(sum(CASE WHEN status='CONFIRMED' THEN actual ELSE amount END),0)
                FROM nucleo_lab.budget_entries WHERE task_id=$2 AND status <> 'RELEASED'
               ) AS task_committed,
               (SELECT COALESCE(sum(exposicion),0) FROM nucleo_lab.budget_accounts
                WHERE project_id=$1) AS project_exposure
        FROM nucleo_lab.projects p
        LEFT JOIN nucleo_lab.budget_accounts a ON a.project_id=p.id AND a.period=$3
        WHERE p.id=$1
        """,
        project_id,
        task_id,
        period,
    )
    if row is None:
        raise BudgetUnavailable("Proyecto sin presupuesto")
    return Budget(
        row["authorized"],
        row["confirmed"],
        row["exposure"],
        row["held"],
        row["task_limit"],
        int(row["task_committed"]),
        int(row["project_exposure"]),
    )


async def _lock_account(conn: Connection, project_id: UUID, period: date) -> None:
    row = await conn.fetchrow(
        """
        SELECT project_id FROM nucleo_lab.budget_accounts
        WHERE project_id=$1 AND period=$2 ORDER BY project_id, period FOR UPDATE
        """,
        project_id,
        period,
    )
    if row is None:
        raise BudgetUnavailable("Cuenta mensual inexistente")


async def _locked_entry(conn: Connection, reservation_id: UUID) -> Record:
    sql = "SELECT * FROM nucleo_lab.budget_entries WHERE reservation_id=$1"
    entry = await conn.fetchrow(sql, reservation_id)
    if entry is None:
        raise BudgetUnavailable("Retención inexistente")
    await lock(conn, BUDGET_PROJECT_LOCK, entry["project_id"])
    await _lock_account(conn, entry["project_id"], entry["period"])
    refreshed = await conn.fetchrow(sql, reservation_id)
    if refreshed is None:
        raise BudgetUnavailable("Retención inexistente")
    return refreshed


async def expose(conn: Connection, reservation_id: UUID) -> None:
    entry = await _locked_entry(conn, reservation_id)
    if entry["status"] != "HELD":
        raise Conflict("Solo una retención activa puede pasar a exposición")
    exposure = await conn.fetchval(
        "SELECT COALESCE(sum(exposicion), 0) FROM nucleo_lab.budget_accounts WHERE project_id=$1",
        entry["project_id"],
    )
    if exposure + entry["amount"] > EXPOSURE_LIMIT:
        raise InsufficientBudget("La acción supera el límite de exposición pendiente")
    await conn.execute(
        """UPDATE nucleo_lab.budget_accounts
           SET retenciones=retenciones-$3, exposicion=exposicion+$3
           WHERE project_id=$1 AND period=$2""",
        entry["project_id"],
        entry["period"],
        entry["amount"],
    )
    await conn.execute(
        "UPDATE nucleo_lab.budget_entries SET status='EXPOSED' WHERE reservation_id=$1",
        reservation_id,
    )


async def confirm(
    conn: Connection,
    reservation_id: UUID,
    actual: int,
    *,
    from_receipt: bool = False,
) -> None:
    money(actual)
    entry = await _locked_entry(conn, reservation_id)
    if entry["status"] == "CONFIRMED" and entry["actual"] == actual:
        return
    if entry["status"] != ("EXPOSED" if from_receipt else "HELD"):
        raise Conflict("No se puede confirmar esta retención")
    if actual > entry["amount"]:
        raise InsufficientBudget("Costo real mayor que la retención")
    held = entry["amount"] if entry["status"] == "HELD" else 0
    exposed = entry["amount"] if entry["status"] == "EXPOSED" else 0
    await conn.execute(
        """UPDATE nucleo_lab.budget_accounts
           SET retenciones=retenciones-$3, exposicion=exposicion-$4, confirmado=confirmado+$5
           WHERE project_id=$1 AND period=$2""",
        entry["project_id"],
        entry["period"],
        held,
        exposed,
        actual,
    )
    await conn.execute(
        "UPDATE nucleo_lab.budget_entries SET status='CONFIRMED', actual=$2 WHERE reservation_id=$1",
        reservation_id,
        actual,
    )


class PostgresBudget:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget:
        async with self.pool.acquire() as conn:
            period = await conn.fetchval(f"SELECT {PERIOD}")
            return await _budget(conn, project_id, task_id, period)

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
        connection: Connection | None = None,
    ) -> UUID:
        if money(monto) == 0:
            raise ValueError("La retención debe ser positiva")
        if connection is not None:
            if not connection.is_in_transaction():
                raise ValueError("Se requiere transacción activa")
            return await self._reserve(connection, project_id, monto, action_id, task_id)
        async with self.pool.acquire() as conn, conn.transaction():
            return await self._reserve(conn, project_id, monto, action_id, task_id)

    @staticmethod
    async def _reserve(
        conn: Connection, project_id: UUID, monto: int, action_id: UUID, task_id: UUID | None,
    ) -> UUID:
        if task_id is not None:
            await lock(conn, TASK_LOCK, task_id)
            actual_project = await conn.fetchval(
                "SELECT project_id FROM nucleo_lab.tasks WHERE task_id=$1",
                task_id,
            )
            if actual_project != project_id:
                raise BudgetUnavailable("La tarea no pertenece al proyecto")
        await lock(conn, BUDGET_ACTION_LOCK, action_id)
        previous = await conn.fetchrow(
            "SELECT * FROM nucleo_lab.budget_entries WHERE action_id=$1",
            action_id,
        )
        if previous is not None:
            if (previous["project_id"], previous["amount"], previous["task_id"]) != (
                project_id,
                monto,
                task_id,
            ):
                raise Conflict("action_id vinculado a otra retención")
            reservation: UUID = previous["reservation_id"]
            return reservation
        await lock(conn, BUDGET_PROJECT_LOCK, project_id)
        period = await conn.fetchval(f"SELECT {PERIOD}")
        await conn.execute(
            """
            INSERT INTO nucleo_lab.budget_accounts (project_id, period, autorizado)
            SELECT id, $2, (autonomous_budget_mxn * 100)::bigint
            FROM nucleo_lab.projects WHERE id=$1 ON CONFLICT DO NOTHING
            """,
            project_id,
            period,
        )
        await _lock_account(conn, project_id, period)
        budget = await _budget(conn, project_id, task_id, period)
        if monto > budget.available or (task_id is not None and not budget.allows(monto)):
            raise InsufficientBudget("Saldo o tope de tarea insuficiente")
        reservation = uuid4()
        await conn.execute(
            """INSERT INTO nucleo_lab.budget_entries
               (reservation_id, project_id, period, task_id, action_id, amount, status)
               VALUES ($1,$2,$3,$4,$5,$6,'HELD')""",
            reservation,
            project_id,
            period,
            task_id,
            action_id,
            monto,
        )
        await conn.execute(
            """UPDATE nucleo_lab.budget_accounts SET retenciones=retenciones+$3
               WHERE project_id=$1 AND period=$2""",
            project_id,
            period,
            monto,
        )
        return reservation

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            await confirm(conn, reservation_id, costo_real)

    async def liberar(self, reservation_id: UUID) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            entry = await _locked_entry(conn, reservation_id)
            if entry["status"] == "RELEASED":
                return
            if entry["status"] != "HELD":
                raise Conflict("La retención ya fue confirmada o tiene efecto incierto")
            await conn.execute(
                """UPDATE nucleo_lab.budget_accounts SET retenciones=retenciones-$3
                   WHERE project_id=$1 AND period=$2""",
                entry["project_id"],
                entry["period"],
                entry["amount"],
            )
            await conn.execute(
                "UPDATE nucleo_lab.budget_entries SET status='RELEASED' WHERE reservation_id=$1",
                reservation_id,
            )
