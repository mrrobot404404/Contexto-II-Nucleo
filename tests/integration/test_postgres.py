import asyncio
from dataclasses import dataclass
from uuid import uuid4

import asyncpg
import pytest

from adapters.checkpoints import Checkpoints
from adapters.postgres_log import PostgresDecisionLog
from core.budget import InsufficientBudget
from core.data import Conflict
from core.fsm import State, StateSnapshot
from interfaces.ports import Head
from tests.conftest import Lab


async def test_hash_chain_diez_entradas_y_deteccion_de_alteracion(lab: Lab) -> None:
    owner = lab.pools["postgres"]
    log = PostgresDecisionLog(lab.pools["core"])
    hashes = await asyncio.gather(
        *(log.registrar({"action": "test", "number": n}) for n in range(10))
    )
    assert len(set(hashes)) == 10
    head = await log.head()
    assert head.seq == 10
    assert await log.verificar_cadena(head)
    for sql in (
        "UPDATE nucleo_lab.decision_log SET event_text='{}'",
        "DELETE FROM nucleo_lab.decision_log",
        "TRUNCATE nucleo_lab.decision_log",
    ):
        with pytest.raises(asyncpg.ObjectNotInPrerequisiteStateError, match="append-only"):
            await owner.execute(sql + (" CASCADE" if sql.startswith("TRUNCATE") else ""))
    async with owner.acquire() as conn, conn.transaction():
        await conn.execute(
            "ALTER TABLE nucleo_lab.decision_log DISABLE TRIGGER decision_log_append_only"
        )
        await conn.execute("UPDATE nucleo_lab.decision_log SET event_text='{}' WHERE log_seq=5")
        await conn.execute(
            "ALTER TABLE nucleo_lab.decision_log ENABLE ALWAYS TRIGGER decision_log_append_only"
        )
    assert not await log.verificar_cadena(head)


async def test_estado_sql_y_compare_and_swap(lab: Lab) -> None:
    task, _ = await lab.task()
    for state in State:
        await lab.pools["postgres"].execute(
            "UPDATE nucleo_lab.tasks SET estado=$2 WHERE task_id=$1",
            task,
            state.value,
        )
    with pytest.raises(asyncpg.CheckViolationError):
        await lab.pools["postgres"].execute(
            "UPDATE nucleo_lab.tasks SET estado='pendiente' WHERE task_id=$1",
            task,
        )
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='CREATED' WHERE task_id=$1",
        task,
    )
    start = StateSnapshot(State.CREATED, 1)
    results = await asyncio.gather(
        *(lab.store.transition(task, start, State.READY, "LAB", "Transición") for _ in range(2))
    )
    assert sorted(results) == [False, True]
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='CREATED',state_version=3 WHERE task_id=$1",
        task,
    )
    assert not await lab.store.transition(task, start, State.READY, "LAB", "Snapshot obsoleto")


async def test_presupuesto_cuenta_tope_tarea_e_idempotencia(lab: Lab) -> None:
    task, _ = await lab.task()
    first = uuid4()
    one = await lab.budget.reservar(lab.project, 4_000, first, task_id=task)
    assert await lab.budget.reservar(lab.project, 4_000, first, task_id=task) == one
    with pytest.raises(Conflict):
        await lab.budget.reservar(lab.project, 4_001, first, task_id=task)
    with pytest.raises(InsufficientBudget):
        await lab.budget.reservar(lab.project, 1_001, uuid4(), task_id=task)
    with pytest.raises(InsufficientBudget):
        await lab.budget.confirmar(one, 4_001)
    await lab.budget.confirmar(one, 3_000)
    await lab.budget.confirmar(one, 3_000)
    two = await lab.budget.reservar(lab.project, 2_000, uuid4(), task_id=task)
    await lab.budget.liberar(two)
    await lab.budget.liberar(two)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.available, budget.held, budget.confirmed, budget.task_committed) == (
        27_000,
        0,
        3_000,
        3_000,
    )


@dataclass
class Witness:
    calls: int = 0
    fail_once: bool = False

    async def put(self, head: Head) -> None:
        self.calls += 1
        if self.fail_once and self.calls == 1:
            raise OSError("temporal")


async def test_checkpoint_doble_reintenta_solo_el_testigo_pendiente(lab: Lab) -> None:
    core = Checkpoints(lab.pools["core"])
    audit = Checkpoints(lab.pools["audit"])
    await core.log.registrar({"example": True})
    head = await core.request()
    assert head is not None
    git, gist = Witness(), Witness(fail_once=True)
    assert await audit.replicate(git, gist) == {head.seq: {"git": True, "gist": False}}
    assert await core.status(head) == {"git": True, "gist": False}
    assert await audit.replicate(git, gist) == {head.seq: {"git": True, "gist": True}}
    assert await core.status(head) == {"git": True, "gist": True}
    assert (git.calls, gist.calls) == (1, 2)
