import asyncio
from uuid import uuid4

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_log import PostgresDecisionLog
from core.approval import ApprovalState
from core.data import Conflict, canonical, sha256
from core.reservas import ReservaTipo
from tests.conftest import Lab
from tests.fixtures import create_request


async def test_approval_atomic_idempotent_and_audit(lab: Lab) -> None:
    request = create_request(lab.project, 5001)
    submission = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    queue = ApprovalQueue(lab.pools["policy"])
    digest = sha256(canonical(request))
    with pytest.raises(Conflict):
        await queue.decide(submission.id, "0" * 64, ApprovalState.APPROVED, "human")
    results = await asyncio.gather(*(
        queue.decide(submission.id, digest, ApprovalState.APPROVED, "human")
        for _ in range(5)
    ))
    assert results == [ApprovalState.APPROVED] * 5
    with pytest.raises(Conflict):
        await queue.decide(submission.id, digest, ApprovalState.REJECTED, "human")
    assert await lab.pools["policy"].fetchval(
        "SELECT count(*) FROM nucleo_lab.approval_decisions"
    ) == 1
    assert await lab.store.get(submission.task_id) is None
    assert await PostgresDecisionLog(lab.pools["core"]).verificar_cadena()
    assert (await queue.digest())["APPROVED"] == 1


async def test_rejection_expiration_and_permissions(lab: Lab) -> None:
    queue = ApprovalQueue(lab.pools["policy"])
    request = create_request(lab.project, 5001)
    a = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    digest = sha256(canonical(request))
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["core"].fetchval(
            "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5)",
            a.id, digest, canonical(request), "APPROVED", "fake",
        )
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["policy"].execute(
            "INSERT INTO nucleo_lab.approval_decisions VALUES ($1,$2,'fake','APPROVED')",
            a.id, digest,
        )
    assert await queue.decide(a.id, digest, ApprovalState.REJECTED, "human") == (
        ApprovalState.REJECTED
    )
    request = create_request(lab.project, 5001)
    b = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    await lab.pools["postgres"].execute(
        """UPDATE nucleo_lab.approval_requests SET expires_at=clock_timestamp()-interval '1 sec'
           WHERE approval_id=$1""", b.id,
    )
    assert await queue.expire_due() == 1
    assert await queue.expire_due() == 0
    assert await queue.decide(
        b.id, sha256(canonical(request)), ApprovalState.APPROVED, "human"
    ) == ApprovalState.EXPIRED
    assert await lab.pools["policy"].fetchval(
        "SELECT count(*) FROM nucleo_lab.approval_decisions WHERE approval_id=$1", b.id
    ) == 0
    assert await PostgresDecisionLog(lab.pools["core"]).verificar_cadena()
    with pytest.raises(Conflict):
        await queue.decide(uuid4(), digest, ApprovalState.APPROVED, "human")


async def test_paused_and_stale_approval(lab: Lab) -> None:
    request = create_request(lab.project, 5001)
    a = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    digest = sha256(canonical(request))
    queue = ApprovalQueue(lab.pools["policy"])
    await lab.store.kill_switch(True)
    with pytest.raises(Conflict, match="PAUSED"):
        await queue.decide(a.id, digest, ApprovalState.APPROVED, "human")
    await lab.store.kill_switch(False)
    await lab.pools["policy"].execute("INSERT INTO nucleo_lab.policy_versions (version) VALUES (2)")
    with pytest.raises(Conflict, match="STALE"):
        await queue.decide(a.id, digest, ApprovalState.APPROVED, "human")
    item = await queue.get(a.id)
    assert item is not None and item.state is ApprovalState.PENDING
