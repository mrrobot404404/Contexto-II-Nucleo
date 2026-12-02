from datetime import timedelta
from uuid import UUID, uuid4

import asyncpg
import pytest

from adapters.postgres_execution import Dispatcher, Fenced, PostgresExecution, PostgresPolicy
from core.budget import InsufficientBudget
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot
from core.permissions import Permissions, Principal
from core.reservas import ReservaTipo
from interfaces.ports import Effect
from tests.conftest import Lab
from tests.fixtures import create_request, state_event


class BalaDouble:
    def __init__(self, *, lose_response: bool = False, actual: int = 0) -> None:
        self.lose_response = lose_response
        self.actual = actual
        self.sends = 0
        self.reads = 0
        self.ledger: dict[str, Document] = {}

    async def execute(self, effect: Effect) -> Document | None:
        self.sends += 1
        assert effect.effect_key not in self.ledger, "Doble ejecución externa"
        receipt = {
            "status": "CONFIRMED",
            "effect_key": effect.effect_key,
            "payload_hash": effect.payload_hash,
            "cost_minor": self.actual,
        }
        self.ledger[effect.effect_key] = receipt
        return None if self.lose_response else receipt

    async def receipt(self, effect: Effect) -> Document | None:
        self.reads += 1
        return self.ledger.get(effect.effect_key)


async def test_t09_duplicado_atrasado_invalido_y_terminal(lab: Lab) -> None:
    task, request = await lab.task()
    first = state_event(request, State.CREATED, State.READY, 2)

    async def consume(event: Document) -> bool:
        return await lab.store.consume_state_event(event, lab.principal, lab.permissions)

    assert await consume(first)
    assert await consume(first)
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    with pytest.raises(Conflict):
        await consume({**first, "occurred_at": "2026-11-29T00:00:00Z"})
    delayed = state_event(request, State.CREATED, State.READY, 2)
    invalid = state_event(request, State.READY, State.ACCEPTED, 3)
    assert not await consume(delayed)
    assert not await consume(invalid)
    assert not await consume(invalid)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_inbox") == 3
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='ABANDONED',state_version=3 WHERE task_id=$1", task
    )
    assert not await consume(state_event(request, State.ABANDONED, State.READY, 4))
    assert not await consume(state_event(request, State.READY, State.ASSIGNED, 3))
    assert await lab.store.get(task) == StateSnapshot(State.ABANDONED, 3)


async def test_t10_fence_vencido_y_worker_viejo(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task)
    old = await lab.lease(task, "old")
    await lab.expire(old)
    with pytest.raises(Fenced):
        await lab.execution.renew(old, timedelta(minutes=1))
    new = await lab.lease(task, "new")
    assert new.fence == old.fence + 1
    bala = BalaDouble()
    dispatch = Dispatcher(lab.execution, bala)
    with pytest.raises(Fenced):
        await dispatch.dispatch(old, action, payload)
    confirmed = await dispatch.dispatch(new, action, payload)
    assert confirmed is not None and bala.sends == 1
    effect = (await lab.execution.lookup(new, action, payload)).effect
    with pytest.raises(Fenced):
        await lab.execution.settle(old, effect, confirmed)


async def test_t12_acl_rechaza_identidad_falsificada(lab: Lab) -> None:
    request = create_request(lab.project)
    submission = await lab.store.submit(request, ReservaTipo.PROYECTO)
    for claimed in ("human_gateway", "policy"):
        event = {
            **request["event"],
            "event_type": "approval.decided",
            "aggregate_type": "approval",
            "aggregate_id": str(submission.id),
            "producer_id": "agent.lab",
            "producer_role": claimed,
            "payload": {"decision": "APPROVED"},
        }
        lab.bus.validate(event)
        with pytest.raises(PermissionError):
            lab.permissions.require_event(Principal("agent.lab", "agent"), event)
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["executor"].execute('SET ROLE "policy"')
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["core"].execute(
            """INSERT INTO nucleo_lab.approval_decisions (approval_id,payload_hash,actor,decision)
               VALUES ($1,$2,'humano','APPROVED')""",
            submission.id,
            sha256(canonical(request)),
        )
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["executor"].execute("INSERT INTO nucleo_lab.policy_versions VALUES (2)")
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["audit"].execute("UPDATE nucleo_lab.mandates SET paused=FALSE")
    assert (
        await lab.pools["core"].fetchval(
            "SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id=$1",
            submission.id,
        )
        == "PENDING"
    )


async def test_t13_pass_sin_criterios_obligatorios(lab: Lab) -> None:
    task, _ = await lab.task(State.VERIFYING)
    state = await lab.store.get(task)
    assert state is not None
    owner = lab.pools["postgres"]
    verifier = lab.pools["verifier"]

    async def report(version: int, evidence: Document) -> None:
        await verifier.execute(
            "INSERT INTO nucleo_lab.verification_runs VALUES ($1,$2,$3,'PASS',$4::jsonb)",
            uuid4(),
            task,
            version,
            canonical(evidence),
        )

    async def accept() -> bool:
        return await lab.store.transition(task, state, State.ACCEPTED, "PASS", "Verificado")

    await report(state.version, {})
    assert not await accept()
    await owner.execute(
        "INSERT INTO nucleo_lab.objective_coverage VALUES ($1,'integridad',TRUE)",
        task,
    )
    await report(state.version, {"integridad": "true"})
    await report(state.version - 1, {"integridad": True})
    assert not await accept()
    assert await lab.store.get(task) == state
    await report(state.version, {"integridad": True})
    assert await accept()
    assert await lab.store.get(task) == StateSnapshot(State.ACCEPTED, state.version + 1)


async def test_t07_doble_gasto_concurrente_200_de_300(lab: Lab) -> None:
    import asyncio

    barrier = asyncio.Barrier(2)

    async def reserve(action: UUID) -> UUID:
        await barrier.wait()
        return await lab.budget.reservar(lab.project, 20_000, action)

    outcomes = await asyncio.gather(reserve(uuid4()), reserve(uuid4()), return_exceptions=True)
    assert sum(isinstance(result, UUID) for result in outcomes) == 1
    assert sum(isinstance(result, InsufficientBudget) for result in outcomes) == 1
    assert (await lab.budget.snapshot(lab.project, None)).available == 10_000
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1


async def test_t08_respuesta_perdida_unknown_y_conciliacion(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, reservation = await lab.action(task, 900)
    assert reservation is not None
    old = await lab.lease(task)
    bala = BalaDouble(lose_response=True, actual=850)
    dispatch = Dispatcher(lab.execution, bala)
    assert await dispatch.dispatch(old, action, payload) is None
    assert await lab.store.block_unknown(task)
    assert await lab.pools["core"].fetchrow(
        "SELECT status,receipt FROM nucleo_lab.effect_receipts WHERE action_id=$1",
        action,
    ) == ("UNKNOWN", None)
    assert (await lab.budget.snapshot(lab.project, task)).exposure == 900
    with pytest.raises(Conflict):
        await lab.budget.liberar(reservation)
    assert await dispatch.dispatch(old, action, payload) is None
    with pytest.raises(Conflict):
        await lab.budget.confirmar(reservation, 850)
    await lab.expire(old)
    await lab.reconnect()
    new = await lab.lease(task, "reconciler", reconcile=True)
    dispatch = Dispatcher(lab.execution, bala)
    receipt = await dispatch.reconcile(new, action, payload)
    assert receipt is not None and receipt["status"] == "CONFIRMED"
    assert await dispatch.reconcile(new, action, payload) == receipt
    assert (bala.sends, bala.reads) == (1, 1)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.exposure, budget.held, budget.confirmed) == (0, 0, 850)
    assert (await lab.store.get(task)) == StateSnapshot(State.BLOCKED, 6)


async def test_t11_cambio_de_politica_invalida_autorizacion(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task)
    lease = await lab.lease(task)
    bala = BalaDouble()
    await lab.pools["policy"].execute("INSERT INTO nucleo_lab.policy_versions (version) VALUES (2)")
    with pytest.raises(PermissionError):
        await Dispatcher(lab.execution, bala).dispatch(lease, action, payload)
    reloaded = PostgresExecution(lab.pools["executor"], Permissions(2, lab.permissions.actions))
    with pytest.raises(PermissionError):
        await Dispatcher(reloaded, bala).dispatch(lease, action, payload)
    assert bala.sends == 0
    await PostgresPolicy(lab.pools["policy"]).authorize(action, 2, sha256(canonical(payload)))
    assert await Dispatcher(reloaded, bala).dispatch(lease, action, payload) is not None
    assert bala.sends == 1
