import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from uuid import UUID

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_execution import Dispatcher
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_resume import PostgresResume
from core.approval import ApprovalState
from core.data import Document, canonical, sha256
from core.fsm import State, StateSnapshot
from core.reservas import ReservaTipo
from tests.acceptance.test_critical import BalaDouble
from tests.conftest import Lab
from tests.fixtures import create_request


def resumer(lab: Lab) -> PostgresResume:
    return PostgresResume(lab.store, lab.budget, lab.permissions)


async def approved(lab: Lab, cents: int = 100) -> tuple[UUID, UUID, Document]:
    request = create_request(lab.project, cents)
    request["event"]["payload"]["resume_action"] = {
        "capability": "lab.record", "payload": {"message": "prueba de reanudación"},
    }
    lab.bus.validate(request["event"])
    sub = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    queue = lab.signed_queue()
    assert await queue.decide(
        sub.id, sha256(canonical(request)), ApprovalState.APPROVED, "human:test"
    ) is ApprovalState.APPROVED
    return sub.id, sub.task_id, request


async def test_r01_flujo_feliz(lab: Lab) -> None:
    approval, task, _ = await approved(lab)
    assert await resumer(lab).resume(approval) == "READY"
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    owner = lab.pools["postgres"]
    assert await owner.fetchval(
        "SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id=$1", approval
    ) == "CONSUMED"
    assert await owner.fetchval(
        """SELECT count(*) FROM nucleo_lab.actions a JOIN nucleo_lab.authorizations z
           USING(action_id) WHERE a.approval_id=$1 AND a.estado='AUTHORIZED'""", approval
    ) == 1
    assert (await lab.budget.snapshot(lab.project, task)).held == 100
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.effect_receipts") == 0
    assert await owner.fetchval(
        """SELECT count(*) FROM nucleo_lab.event_outbox
           WHERE body->>'event_type'='approval.decided'"""
    ) == 1
    assert await PostgresDecisionLog(lab.pools["core"]).verificar_cadena()


@pytest.mark.parametrize("changed", ["payload", "policy", "mandate", "stored"])
async def test_r02_alteracion(lab: Lab, changed: str) -> None:
    approval, task, request = await approved(lab)
    candidate = deepcopy(request)
    if changed == "payload":
        candidate["event"]["payload"]["resume_action"]["payload"]["message"] = "otro"
    elif changed == "policy":
        await lab.pools["policy"].execute("INSERT INTO nucleo_lab.policy_versions(version) VALUES(2)")
    elif changed == "mandate":
        await lab.pools["postgres"].execute("INSERT INTO nucleo_lab.mandates(version) VALUES(2)")
    else:
        await lab.pools["postgres"].execute(
            """UPDATE nucleo_lab.approval_requests
               SET payload=jsonb_set(payload,'{event,payload,resume_action,payload,message}',
               '"otro"'::jsonb) WHERE approval_id=$1""", approval,
        )
    assert await resumer(lab).resume(approval, candidate) == "CORRECTING"
    assert (await lab.store.get(task)) == StateSnapshot(State.CORRECTING, 2)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0


async def test_r03_presupuesto_agotado(lab: Lab) -> None:
    approval, task, _ = await approved(lab)
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.projects SET autonomous_budget_mxn=0 WHERE id=$1", lab.project
    )
    assert await resumer(lab).resume(approval) == "BLOCKED"
    owner = lab.pools["postgres"]
    assert await owner.fetchval(
        "SELECT reason_code FROM nucleo_lab.tasks WHERE task_id=$1", task
    ) == "INSUFFICIENT_BUDGET"
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0
    assert "INSUFFICIENT_BUDGET" in (await ApprovalQueue(lab.pools["policy"]).notices())[0][1]


@pytest.mark.parametrize("before_commit", [True, False])
async def test_r04_idempotencia_reinicio(lab: Lab, before_commit: bool) -> None:
    approval, task, _ = await approved(lab)
    if before_commit:
        await lab.inject("authorizations")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await resumer(lab).resume(approval)
        await lab.recover("authorizations")
        assert await lab.store.get(task) is None
        assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
        assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0
    else:
        assert await resumer(lab).resume(approval) == "READY"
    await lab.reconnect()
    results = await asyncio.gather(*(resumer(lab).resume(approval) for _ in range(5)))
    assert results.count("READY") == int(before_commit)
    assert results.count("CONSUMED") == 5-int(before_commit)
    owner = lab.pools["postgres"]
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.actions") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.authorizations") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.effect_receipts") == 0


async def test_absencia_congela_sin_revocar_expirados(lab: Lab) -> None:
    approval, _, _ = await approved(lab)
    owner = lab.pools["postgres"]
    await owner.execute(
        "UPDATE nucleo_lab.human_clock SET last_seen=clock_timestamp()-interval '30 hours'"
    )
    await owner.execute(
        """UPDATE nucleo_lab.approval_requests
           SET created_at=clock_timestamp()-interval '10 hours',
               expires_at=clock_timestamp()-interval '1 hour' WHERE approval_id=$1""", approval
    )
    assert await resumer(lab).resume(approval) == "ABSENT"
    queue = ApprovalQueue(lab.pools["policy"])
    proof = lab.presence_signer.sign(123, 123, int(datetime.now(UTC).timestamp()), 1)
    assert await queue.note_activity(proof)
    assert await owner.fetchval(
        "SELECT expires_at>clock_timestamp() FROM nucleo_lab.approval_requests WHERE approval_id=$1",
        approval,
    )
    assert await resumer(lab).resume(approval) == "READY"


async def test_legacy_no_autoriza_accion_inventada(lab: Lab) -> None:
    request = create_request(lab.project, 5001)
    sub = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    await lab.signed_queue().decide(
        sub.id, sha256(canonical(request)), ApprovalState.APPROVED, "human:test"
    )
    assert await resumer(lab).resume(sub.id) == "CORRECTING"
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0

async def test_r04_reinicio_despacho_con_recibo_perdido(lab: Lab) -> None:
    approval, task, request = await approved(lab)
    assert await resumer(lab).resume(approval) == "READY"
    action_id = await lab.pools["core"].fetchval(
        "SELECT action_id FROM nucleo_lab.actions WHERE approval_id=$1", approval
    )
    payload = request["event"]["payload"]["resume_action"]["payload"]
    for target in (State.ASSIGNED, State.RUNNING):
        snapshot = await lab.store.get(task)
        assert snapshot is not None
        assert await lab.store.transition(task, snapshot, target, "LAB", "Simulación")
    lease = await lab.lease(task)
    bala = BalaDouble(lose_response=True, actual=80)
    assert await Dispatcher(lab.execution, bala).dispatch(lease, action_id, payload) is None
    assert bala.sends == 1
    assert await lab.store.block_unknown(task)
    await lab.expire(lease)
    await lab.reconnect()
    assert await resumer(lab).resume(approval) == "CONSUMED"
    new_lease = await lab.lease(task, "reconciler", reconcile=True)
    worker = Dispatcher(lab.execution, bala)
    assert await worker.dispatch(new_lease, action_id, payload) is None
    receipt = await worker.reconcile(new_lease, action_id, payload)
    assert receipt is not None and receipt["status"] == "CONFIRMED"
    assert (bala.sends, bala.reads) == (1, 1)
    balance = await lab.budget.snapshot(lab.project, task)
    assert (balance.held, balance.exposure, balance.confirmed) == (0, 0, 80)
