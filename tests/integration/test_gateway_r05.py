import asyncio
import json
from datetime import UTC, datetime
from uuid import uuid4

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_log import PostgresDecisionLog
from adapters.telegram_approval import (
    Gateway,
    PollState,
    RetryableSend,
    TelegramUnavailable,
    poll_once,
)
from adapters.telegram_deliveries import Deliveries
from core.approval import ApprovalState
from core.approval_signature import sign_approval
from core.data import Conflict, Document, canonical, sha256
from core.reservas import ReservaTipo
from tests.conftest import Lab
from tests.fixtures import create_request


class Wire:
    def __init__(self) -> None:
        self.sent = 0
        self.failure: TelegramUnavailable | None = None
        self.updates: list[Document] = []
        self.last: Document = {}

    async def call(self, method: str, payload: Document) -> object:
        if method == "getUpdates":
            return self.updates
        if method == "sendMessage":
            self.sent += 1
            self.last = payload
            if self.failure:
                raise self.failure
            return {"message_id": self.sent}
        return True


def gateway(lab: Lab, wire: Wire) -> Gateway:
    queue = ApprovalQueue(lab.pools["policy"])
    return Gateway(queue, wire, 123, b"k" * 32, presence=queue,
                   deliveries=Deliveries(queue.pool, 123), signing_key=lab.signing_key)


async def test_confirmed_concurrent_and_restart(lab: Lab) -> None:
    await lab.store.submit(create_request(lab.project, 5001), ReservaTipo.PRESUPUESTO)
    wire = Wire()
    await asyncio.gather(*(gateway(lab, wire).notify() for _ in range(4)))
    assert wire.sent == 1
    await lab.reconnect()
    await gateway(lab, wire).notify()
    row = await lab.pools["policy"].fetchrow("SELECT * FROM nucleo_lab.telegram_deliveries")
    assert (wire.sent, row["status"], row["message_id"], row["attempts"]) == (1, "SENT", 1, 1)


async def test_ack_loss_and_explicit_resend_deduplicated(lab: Lab) -> None:
    await lab.store.submit(create_request(lab.project, 5001), ReservaTipo.PRESUPUESTO)
    wire = Wire()
    wire.failure = TelegramUnavailable()
    await gateway(lab, wire).notify()
    await lab.reconnect()
    worker = gateway(lab, wire)
    await worker.notify()
    assert worker.deliveries and await worker.deliveries.unknown_count() == 1
    assert wire.sent == 1
    wire.failure = None
    msg = {"from": {"id": 123}, "chat": {"id": 123, "type": "private"}}
    await worker.handle({"update_id": 1, "message": {**msg, "text": "/digest"}})
    assert "Entregas inciertas: 1" in wire.last["text"]
    update = {"update_id": 2, "message": {**msg, "text": "/pending"}}
    await worker.handle(update)
    await worker.handle(update)
    assert wire.sent == 3
    assert await worker.deliveries.unknown_count() == 0


async def test_abandoned_claim_fenced_after_expiry(lab: Lab) -> None:
    db = lab.pools["policy"]
    ledger = Deliveries(db, 123)
    assert await ledger.claim("notice:synthetic") == (1, 1)
    await db.execute("UPDATE nucleo_lab.telegram_deliveries SET lease_until=now()")
    await ledger.recover()
    assert await ledger.claim("notice:synthetic") is None
    assert await ledger.claim("notice:synthetic", 11) == (2, 1)
    assert not await ledger.finish("notice:synthetic", 1, "SENT", message_id=1)
    assert await ledger.finish("notice:synthetic", 2, "SENT", message_id=2)


async def test_pre_send_retry_survives_restart(lab: Lab) -> None:
    await lab.store.submit(create_request(lab.project, 5001), ReservaTipo.PRESUPUESTO)
    wire = Wire()
    wire.failure = RetryableSend(120)
    await gateway(lab, wire).notify()
    await lab.reconnect()
    await gateway(lab, wire).notify()
    db = lab.pools["policy"]
    row = await db.fetchrow("""SELECT status,next_attempt_at-updated_at AS delay
                               FROM nucleo_lab.telegram_deliveries""")
    assert wire.sent == 1 and row["status"] == "PENDING" and row["delay"].total_seconds() > 119
    await db.execute("UPDATE nucleo_lab.telegram_deliveries SET next_attempt_at=now()")
    wire.failure = None
    await gateway(lab, wire).notify()
    assert wire.sent == 2


async def test_cursor_restart_and_callback_replay(lab: Lab) -> None:
    await lab.store.submit(create_request(lab.project, 5001), ReservaTipo.PRESUPUESTO)
    wire = Wire()
    worker = gateway(lab, wire)
    await worker.notify()
    button = wire.last["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    wire.updates = [{"update_id": 37, "callback_query": {"id": "click", "data": button,
                     "from": {"id": 123}, "message": {"chat": {"type": "private", "id": 123}}}}]
    # Simulate the crash after effects committed but before saving the polling cursor.
    await worker.handle(wire.updates[0])
    await lab.reconnect()
    worker = gateway(lab, wire)
    assert worker.deliveries
    state = PollState(await worker.deliveries.offset())
    await poll_once(worker, wire, state)
    assert await worker.deliveries.offset() == 38
    await poll_once(worker, wire, state)
    assert wire.sent == 2
    assert await lab.pools["policy"].fetchval("SELECT count(*) FROM nucleo_lab.approval_decisions") == 1


@pytest.mark.parametrize("reason", ["PAUSED", "STALE", "ABSENT"])
async def test_denial_disconnect_rollback_and_concurrent_replay(lab: Lab, reason: str) -> None:
    request = create_request(lab.project, 5001)
    submission = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    policy = lab.pools["policy"]
    admin = lab.pools["postgres"]
    if reason == "STALE":
        await policy.execute("INSERT INTO nucleo_lab.policy_versions(version) VALUES(2)")
    elif reason == "ABSENT":
        await admin.execute("UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '25 hours'")
    else:
        await lab.store.kill_switch(True)
    wire = Wire()
    await gateway(lab, wire).notify()
    assert wire.sent == 0
    attempt = uuid4()
    actor = "private-claimed-actor"
    digest = sha256(canonical(request))
    proof = sign_approval(lab.signing_key, submission.id, digest, "APPROVED", actor,
                          attempt, int(datetime.now(UTC).timestamp()))
    # Drop a real LAB database session after append, before commit.
    conn = await asyncpg.connect(lab.settings.pg_url("policy"))
    try:
        await conn.execute("BEGIN")
        assert await conn.fetchval(
            "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5,$6,$7,$8)", submission.id, digest,
            canonical(request), "APPROVED", actor, attempt, proof.timestamp, proof.signature,
        ) == reason
        assert await admin.fetchval("SELECT pg_terminate_backend($1)", conn.get_server_pid())
    finally:
        await conn.close()
    assert not await admin.fetchval("SELECT count(*) FROM nucleo_lab.approval_denials")
    queue = ApprovalQueue(policy)

    async def denied() -> None:
        with pytest.raises(Conflict, match=reason):
            await queue.decide(submission.id, digest, ApprovalState.APPROVED, actor, attempt, proof)

    await asyncio.gather(*(denied() for _ in range(4)))
    rows = await admin.fetch("""SELECT event_text FROM nucleo_lab.approval_denials
                                JOIN nucleo_lab.decision_log USING(log_seq)""")
    assert len(rows) == 1 and actor not in rows[0]["event_text"]
    event = json.loads(rows[0]["event_text"])
    assert event["reason_code"] == reason and event["attempt_id"] == str(attempt)
    assert event["active_policy"] == (2 if reason == "STALE" else 1)
    assert event["presented_policy"] == 1 and "payload" not in event
    assert await PostgresDecisionLog(lab.pools["audit"]).verificar_cadena()
    assert not await policy.fetchval("SELECT count(*) FROM nucleo_lab.approval_decisions")
    item = await queue.get(submission.id)
    assert item and item.state == ApprovalState.PENDING


async def test_db_loss_between_ack_and_receipt_on_resume_notice(lab: Lab) -> None:
    req = await lab.store.submit(create_request(lab.project, 5001), ReservaTipo.PRESUPUESTO)
    queue = ApprovalQueue(lab.pools["policy"])
    assert await queue.expire_due() == 0
    await lab.store.kill_switch(True)  # Isolate the resume notice from request notifications.
    await lab.pools["core"].execute(
        "INSERT INTO nucleo_lab.resume_notices VALUES($1,'LAB notice',NULL)", req.id,
    )

    class Disconnected(Deliveries):
        async def finish(self, key: str, fence: int, status: str, reason: str | None = None,
                         delay: float = 0, message_id: int | None = None) -> bool:
            raise asyncpg.ConnectionDoesNotExistError("synthetic ACK/DB boundary")

    wire = Wire()
    worker = Gateway(queue, wire, 123, b"k" * 32, presence=queue,
                     deliveries=Disconnected(queue.pool, 123))
    with pytest.raises(asyncpg.ConnectionDoesNotExistError):
        await worker.notify()
    assert wire.sent == 1
    await lab.reconnect()
    db = lab.pools["policy"]
    await db.execute("UPDATE nucleo_lab.telegram_deliveries SET lease_until=now()")
    worker = gateway(lab, wire)
    await worker.notify()
    assert worker.deliveries and await worker.deliveries.unknown_count() == 1
    assert wire.sent == 1
    assert await db.fetchval("SELECT sent_at FROM nucleo_lab.resume_notices") is None
    await worker.notify(manual=88)
    assert wire.sent == 2
    assert await db.fetchval("SELECT sent_at FROM nucleo_lab.resume_notices") is not None
