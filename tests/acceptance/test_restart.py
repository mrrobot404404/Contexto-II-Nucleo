from uuid import UUID

import asyncpg
import pytest

from adapters.postgres_execution import Dispatcher
from core.fsm import State, StateSnapshot
from core.reservas import ReservaTipo
from tests.acceptance.test_critical import BalaDouble
from tests.conftest import Lab
from tests.fixtures import create_request, state_event


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
@pytest.mark.parametrize("reservation", [ReservaTipo.NINGUNA, ReservaTipo.PROYECTO])
async def test_t16_reinicio_intake(lab: Lab, before_commit: bool, reservation: ReservaTipo) -> None:
    request = create_request(lab.project)
    task_id = UUID(request["event"]["task_id"])
    if before_commit:
        await lab.inject("event_outbox")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.store.submit(request, reservation)
        await lab.recover("event_outbox")
        assert await lab.store.get(task_id) is None
        for table in ("artifact_refs", "approval_requests", "event_outbox", "decision_log"):
            assert await lab.pools["core"].fetchval(f"SELECT count(*) FROM nucleo_lab.{table}") == 0
    else:
        await lab.store.submit(request, reservation)  # Se pierde la respuesta al cliente.
    await lab.reconnect()
    result = await lab.store.submit(request, reservation)
    assert result.task_id == task_id
    assert (await lab.store.get(task_id) is not None) == (reservation is ReservaTipo.NINGUNA)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_outbox") == 1
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.decision_log") == 1
    assert await lab.pools["core"].fetchval(
        "SELECT count(*) FROM nucleo_lab.approval_requests"
    ) == (reservation is ReservaTipo.PROYECTO)


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_inbox_y_cas(lab: Lab, before_commit: bool) -> None:
    task, request = await lab.task()
    event = state_event(request, State.CREATED, State.READY, 2)
    if before_commit:
        await lab.inject("event_inbox")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.store.consume_state_event(event, lab.principal, lab.permissions)
        await lab.recover("event_inbox")
        assert await lab.store.get(task) == StateSnapshot(State.CREATED, 1)
    else:
        await lab.store.consume_state_event(event, lab.principal, lab.permissions)
    await lab.reconnect()
    assert await lab.store.consume_state_event(event, lab.principal, lab.permissions)
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_inbox") == 1


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_claim_y_exposicion(lab: Lab, before_commit: bool) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task, 100)
    lease = await lab.lease(task)
    if before_commit:
        await lab.inject("effect_receipts")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.execution.claim(lease, action, payload)
        await lab.recover("effect_receipts")
    else:
        assert (await lab.execution.claim(lease, action, payload)).created
    await lab.reconnect()
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.held, budget.exposure) == ((100, 0) if before_commit else (0, 100))
    bala = BalaDouble()
    dispatch = Dispatcher(lab.execution, bala)
    found = await dispatch.dispatch(lease, action, payload)
    if before_commit:
        assert found is not None and bala.sends == 1
    else:
        assert found is None and bala.sends == 0
        assert await dispatch.reconcile(lease, action, payload) is None


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_recibo_y_confirmacion(lab: Lab, before_commit: bool) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task, 100)
    lease = await lab.lease(task)
    bala = BalaDouble(actual=50)
    dispatch = Dispatcher(lab.execution, bala)
    if before_commit:
        await lab.inject("effect_receipts", "UPDATE")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await dispatch.dispatch(lease, action, payload)
        await lab.recover("effect_receipts")
        previous = await lab.budget.snapshot(lab.project, task)
        assert (previous.exposure, previous.confirmed) == (100, 0)
    else:
        assert await dispatch.dispatch(lease, action, payload) is not None
    await lab.reconnect()
    dispatch = Dispatcher(lab.execution, bala)
    assert await dispatch.reconcile(lease, action, payload) is not None
    assert bala.sends == 1 and bala.reads == int(before_commit)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.held, budget.exposure, budget.confirmed) == (0, 0, 50)


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
@pytest.mark.parametrize("operation", ["reservar", "confirmar", "liberar"])
async def test_t16_reinicio_presupuesto(lab: Lab, before_commit: bool, operation: str) -> None:
    from uuid import uuid4

    task, _ = await lab.task()
    action = uuid4()
    reservation = None
    if operation != "reservar":
        reservation = await lab.budget.reservar(lab.project, 100, action, task_id=task)

    async def write() -> UUID | None:
        if operation == "reservar":
            return await lab.budget.reservar(lab.project, 100, action, task_id=task)
        assert reservation is not None
        if operation == "confirmar":
            await lab.budget.confirmar(reservation, 80)
        else:
            await lab.budget.liberar(reservation)
        return None

    original = None
    if before_commit:
        # En reserva, el asiento se inserta antes de incrementar la retención.
        # En confirmación y liberación, los contadores cambian antes del asiento.
        table = "budget_accounts" if operation == "reservar" else "budget_entries"
        await lab.inject(table, "UPDATE")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await write()
        await lab.recover(table)
        budget = await lab.budget.snapshot(lab.project, task)
        assert budget.confirmed == 0 and budget.held == (0 if operation == "reservar" else 100)
    else:
        original = await write()
    await lab.reconnect()
    result = await write()
    if original is not None:
        assert result == original
    budget = await lab.budget.snapshot(lab.project, task)
    assert budget.held == (100 if operation == "reservar" else 0)
    assert budget.confirmed == (80 if operation == "confirmar" else 0)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1
