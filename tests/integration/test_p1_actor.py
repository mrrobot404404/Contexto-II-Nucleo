import json
from datetime import UTC, datetime
from uuid import uuid4

import asyncpg
import pytest

from adapters.postgres_log import PostgresDecisionLog
from core.approval_signature import sign_approval
from core.data import canonical, sha256
from core.reservas import ReservaTipo
from tests.conftest import Lab
from tests.fixtures import create_request


async def test_p1_signature_boundary_and_replay(lab: Lab) -> None:
    request = create_request(lab.project, 5001)
    submission = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    admin, policy = lab.pools["postgres"], lab.pools["policy"]
    body = canonical(request)
    digest = sha256(body)
    actor, attempt = "telegram:123", uuid4()
    timestamp = int(datetime.now(UTC).timestamp())
    valid = sign_approval(lab.signing_key, submission.id, digest, "APPROVED", actor,
                          attempt, timestamp)
    before = await admin.fetchval("SELECT count(*) FROM nucleo_lab.decision_log")
    args = (submission.id, digest, body, "APPROVED", actor, attempt)
    unsigned = "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5,$6)"
    signed = "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5,$6,$7,$8)"
    assert await policy.fetchval(unsigned, *args) == "CONFLICT"
    assert await policy.fetchval(signed, *args, timestamp, "0" * 64) == "CONFLICT"
    assert await policy.fetchval(signed, *args, timestamp, None) == "CONFLICT"
    assert await policy.fetchval(signed, *args[:4], "other", attempt,
                                 timestamp, valid.signature) == "CONFLICT"
    assert await policy.fetchval(signed, *args[:3], "REJECTED", actor, attempt,
                                 timestamp, valid.signature) == "CONFLICT"
    assert await policy.fetchval(signed, args[0], digest, "{}", *args[3:],
                                 timestamp, valid.signature) == "CONFLICT"
    stale = sign_approval(lab.signing_key, submission.id, digest, "APPROVED", actor,
                          attempt, timestamp - 600)
    assert await policy.fetchval(signed, *args, stale.timestamp, stale.signature) == "CONFLICT"
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.decision_log") == before
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.approval_denials") == 0
    assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.approval_signed_attempts") == 0
    assert await PostgresDecisionLog(lab.pools["audit"]).verificar_cadena()
    assert await policy.fetchval(signed, *args, timestamp, valid.signature) == "APPROVED"
    assert await policy.fetchval(signed, *args, timestamp, valid.signature) == "APPROVED"
    other = sign_approval(lab.signing_key, submission.id, digest, "APPROVED", actor,
                          attempt, timestamp + 1)
    assert await policy.fetchval(signed, *args, other.timestamp, other.signature) == "CONFLICT"
    events = await admin.fetch("SELECT event_text FROM nucleo_lab.decision_log WHERE log_seq>$1", before)
    assert len(events) == 1
    event = json.loads(events[0]["event_text"])
    assert event["identity_verified"] is True and event["signature_scheme"] == "HMAC-SHA256"
    assert event["signature_hash"] and event["attempt_id"] == str(attempt)
    assert await PostgresDecisionLog(lab.pools["audit"]).verificar_cadena()


async def test_p1_key_and_old_entrypoints_denied(lab: Lab) -> None:
    policy = lab.pools["policy"]
    for role in ("core", "policy", "executor", "verifier", "audit"):
        with pytest.raises(asyncpg.InsufficientPrivilegeError):
            await lab.pools[role].fetchval("SELECT secret FROM nucleo_lab.approval_signing_key")
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await policy.fetchval(
            "SELECT nucleo_lab.resolve_approval_0003($1,$2,$3,$4,$5)",
            uuid4(), "0" * 64, "{}", "APPROVED", "fake",
        )
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await policy.fetchval(
            "SELECT nucleo_lab.resolve_approval_p1_inner($1,$2,$3,$4,$5,$6,$7)",
            uuid4(), "0" * 64, "{}", "APPROVED", "fake", uuid4(), "0" * 64,
        )
