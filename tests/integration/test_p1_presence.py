import asyncio
from dataclasses import replace
from datetime import UTC, datetime

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_log import PostgresDecisionLog
from adapters.telegram_approval import Gateway
from core.data import Document
from core.presence_signature import PresenceSigner
from tests.conftest import Lab


async def test_presence_auth_replay_rotation(lab: Lab) -> None:
    admin = lab.pools["postgres"]
    queue = ApprovalQueue(lab.pools["policy"])
    await admin.execute(
        "UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '25 hours'",
    )
    timestamp = int(datetime.now(UTC).timestamp())
    proof = lab.presence_signer.sign(123, 123, timestamp, 10)
    before = await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock")
    assert not await queue.note_activity(replace(proof, signature="0" * 64))
    assert not await queue.note_activity(replace(proof, chat_id=124))
    assert not await queue.note_activity(replace(proof, actor_id=124))
    assert not await queue.note_activity(replace(proof, version=2))
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == before
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.presence_receipts") == 0
    assert all(await asyncio.gather(*(queue.note_activity(proof) for _ in range(4))))
    confirmed = await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock")
    assert confirmed == datetime.fromtimestamp(timestamp, UTC)
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.presence_receipts") == 1
    assert not await queue.note_activity(lab.presence_signer.sign(123, 123, timestamp-1, 10))
    await admin.execute("UPDATE nucleo_lab.presence_keys SET material=NULL")
    assert await queue.note_activity(proof)
    assert not await queue.note_activity(lab.presence_signer.sign(123, 123, timestamp, 11))
    with pytest.raises(asyncpg.PostgresError):
        await admin.execute("UPDATE nucleo_lab.presence_keys SET material=$1",
                            lab.presence_signer.key)
    new = PresenceSigner("lab-v2", b"r" * 32)
    await admin.execute(
        "INSERT INTO nucleo_lab.presence_keys(kid,actor_id,material) VALUES($1,123,$2)",
        new.kid, new.key,
    )
    assert not await queue.note_activity(new.sign(123, 123, timestamp+600, 12))
    assert not await queue.note_activity(new.sign(123, 123, timestamp-600, 13))
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == confirmed
    assert await PostgresDecisionLog(lab.pools["audit"]).verificar_cadena()


async def test_presence_privileges_and_key_domain(lab: Lab) -> None:
    admin = lab.pools["postgres"]
    for role in ("core", "policy", "executor", "verifier", "audit"):
        pool = lab.pools[role]
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            await pool.fetchval("SELECT material FROM nucleo_lab.presence_keys")
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            await pool.fetchval("SELECT nucleo_lab.record_human_activity(clock_timestamp())")
        assert bool(await admin.fetchval(
            "SELECT has_function_privilege($1,"
            "'nucleo_lab.verify_presence(integer,text,bigint,bigint,bigint,bigint,text)',"
            "'EXECUTE')", role,
        )) == (role == "policy")
    assert not await admin.fetchval(
        """SELECT EXISTS(SELECT 1 FROM pg_proc p,
           aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) acl
           WHERE p.oid='nucleo_lab.verify_presence(integer,text,bigint,bigint,bigint,bigint,text)'
               ::regprocedure AND acl.grantee=0 AND acl.privilege_type='EXECUTE')""",
    )
    with pytest.raises(asyncpg.PostgresError):
        await admin.execute(
            "INSERT INTO nucleo_lab.presence_keys(kid,actor_id,material) VALUES('bad',123,$1)",
            lab.signing_key,
        )
    with pytest.raises(asyncpg.PostgresError):
        await admin.execute("UPDATE nucleo_lab.approval_signing_key SET secret=$1",
                            lab.presence_signer.key)


class PresenceTransport:
    def __init__(self) -> None:
        self.messages: list[object] = []

    async def call(self, method: str, payload: Document) -> object:
        if method == "answerCallbackQuery":
            return True
        assert method == "sendMessage"
        self.messages.append(payload["text"])
        return {"message_id": 1}


async def test_gateway_presence_rotation(lab: Lab) -> None:
    admin = lab.pools["postgres"]
    queue = ApprovalQueue(lab.pools["policy"])
    transport = PresenceTransport()
    await admin.execute("UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '10 seconds'")
    timestamp = int(await admin.fetchval("SELECT extract(epoch FROM clock_timestamp())")) - 3
    before = await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock")

    def update(nonce: int, stamp: int = timestamp) -> Document:
        return {"update_id": nonce, "message": {"from": {"id": 123},
                "chat": {"id": 123, "type": "private"}, "date": stamp,
                "text": "/present"}}

    gateway = Gateway(queue, transport, 123, b"c" * 32, presence=queue)
    await gateway.handle(update(100))
    assert transport.messages[-1] == "No se pudo confirmar la presencia LAB."
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == before
    gateway = Gateway(queue, transport, 123, b"c" * 32, presence=queue,
                      presence_signer=lab.presence_signer)
    await gateway.handle(update(101))
    assert str(transport.messages[-1]).startswith("Presencia LAB confirmada.")
    confirmed = await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock")
    assert confirmed == datetime.fromtimestamp(timestamp, UTC)
    await admin.execute("UPDATE nucleo_lab.presence_keys SET material=NULL")
    await gateway.handle(update(102, timestamp + 1))
    assert transport.messages[-1] == "No se pudo confirmar la presencia LAB."
    new = PresenceSigner("gateway-v2", b"r" * 32)
    await admin.execute(
        "INSERT INTO nucleo_lab.presence_keys(kid,actor_id,material) VALUES($1,123,$2)",
        new.kid, new.key,
    )
    gateway = Gateway(queue, transport, 123, b"c" * 32, presence=queue,
                      presence_signer=new)
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == confirmed
    await gateway.handle(update(103))
    assert transport.messages[-1] == "No se pudo confirmar la presencia LAB."
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == confirmed
    await gateway.handle(update(104, timestamp + 1))
    assert str(transport.messages[-1]).startswith("Presencia LAB confirmada.")
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == (
        datetime.fromtimestamp(timestamp + 1, UTC)
    )


async def test_gateway_presence_channel_and_callback(lab: Lab) -> None:
    admin = lab.pools["postgres"]
    queue = ApprovalQueue(lab.pools["policy"])
    transport = PresenceTransport()
    gateway = Gateway(queue, transport, 123, b"c" * 32, presence=queue,
                      signing_key=lab.signing_key, presence_signer=lab.presence_signer)
    await admin.execute("UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '10 seconds'")
    before = await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock")
    stamp = int(await admin.fetchval("SELECT extract(epoch FROM clock_timestamp())")) - 2
    for sender, chat in (
        ({"id": 124}, {"id": 123, "type": "private"}),
        ({"id": 123}, {"id": 124, "type": "private"}),
        ({"id": 123}, {"id": 123, "type": "group"}),
        ({"id": 123, "is_bot": True}, {"id": 123, "type": "private"}),
    ):
        await gateway.handle({"update_id": 200, "message": {
            "from": sender, "chat": chat, "date": stamp, "text": "/present",
        }})
    await gateway.handle({"update_id": 201, "callback_query": {
        "id": "synthetic", "data": "invalid", "from": {"id": 123},
        "message": {"chat": {"id": 123, "type": "private"}, "date": stamp},
    }})
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == before
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.presence_receipts") == 0
    await gateway.handle({"update_id": 202, "message": {
        "from": {"id": 123}, "chat": {"id": 123, "type": "private"},
        "date": stamp, "text": "mensaje privado",
    }})
    assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == (
        datetime.fromtimestamp(stamp, UTC)
    )
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.presence_receipts") == 1
