"""Ensayo destructivo únicamente sobre bases sintéticas de la fixture LAB."""
import asyncio
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_log import PostgresDecisionLog
from core.presence_signature import PresenceSigner
from tests.conftest import Lab
from tests.integration.test_approval_resume import approved


async def pg_tool(lab: Lab, command: str, database: str, archive: Path) -> None:
    assert database.startswith("nucleo_test_")
    assert command in ("pg_dump", "pg_restore")
    settings = lab.settings
    container = os.environ.get("NUCLEO_TEST_PG_CONTAINER")
    prefix = ["docker", "exec", "-i", "--env", "PGPASSWORD", container] if container else []
    host = "127.0.0.1" if container else settings.pg_host
    port = "5432" if container else str(settings.pg_port)
    args = ["--format=custom"] if command == "pg_dump" else ["--exit-on-error"]
    # Stream the archive; the matching server-image client never sees host paths.
    with archive.open("wb" if command == "pg_dump" else "rb") as handle:
        proc = await asyncio.create_subprocess_exec(
            *prefix, command, "--host", host, "--port", port,
            "--username", "postgres", "--no-password", "--dbname", database, *args,
            env={**os.environ, "PGPASSWORD": settings.secret("postgres")},
            stdin=handle if command == "pg_restore" else asyncio.subprocess.DEVNULL,
            stdout=handle if command == "pg_dump" else asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
        except TimeoutError:
            proc.kill()
            await proc.wait()
            raise
    assert proc.returncode == 0, stderr.decode()


async def test_p1_presence_logical_restore(lab: Lab, tmp_path: Path) -> None:
    source = lab.settings.pg_database
    target = f"nucleo_test_restore_{uuid4().hex}"
    assert source.startswith("nucleo_test_") and source != target
    approval, _, _ = await approved(lab)
    owner = lab.pools["postgres"]
    await owner.execute("UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '10 seconds'")
    stamp = int(await owner.fetchval("SELECT extract(epoch FROM clock_timestamp())")) - 2
    proof = lab.presence_signer.sign(123, 123, stamp, 701)
    assert await ApprovalQueue(lab.pools["policy"]).note_activity(proof)
    log = PostgresDecisionLog(lab.pools["audit"])
    checkpoint = await log.head()
    assert checkpoint.seq > 0 and await log.verificar_cadena(checkpoint)
    archive = tmp_path / "p1b.dump"
    await pg_tool(lab, "pg_dump", source, archive)
    assert archive.stat().st_size > 0

    base = lab.settings.model_copy(update={"pg_database": "nucleo"})
    control = await asyncpg.connect(base.pg_url("postgres"))
    restored = Lab(lab.settings.model_copy(update={"pg_database": target}))
    try:
        await lab.close()
        await control.execute(f'DROP DATABASE "{source}" WITH (FORCE)')
        assert not await control.fetchval("SELECT 1 FROM pg_database WHERE datname=$1", source)
        await control.execute(f'CREATE DATABASE "{target}"')
        await pg_tool(lab, "pg_restore", target, archive)
        await restored.connect()
        admin = restored.pools["postgres"]
        assert await admin.fetchval(
            "SELECT version_num FROM alembic_version_nucleo_lab"
        ) == "0006_p1_presence"
        assert await admin.fetchval(
            "SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id=$1", approval
        ) == "APPROVED"
        audit = PostgresDecisionLog(restored.pools["audit"])
        assert await audit.head() == checkpoint
        assert await audit.verificar_cadena(checkpoint)
        queue = ApprovalQueue(restored.pools["policy"])
        assert await queue.note_activity(proof)
        assert not await queue.note_activity(lab.presence_signer.sign(123, 123, stamp - 1, 701))
        assert await admin.fetchval("SELECT last_seen FROM nucleo_lab.human_clock") == (
            datetime.fromtimestamp(stamp, UTC)
        )
        assert await admin.fetchval("SELECT count(*) FROM nucleo_lab.presence_receipts") == 1

        async with restored.pools["policy"].acquire() as conn, conn.transaction():
            assert await conn.fetchval(
                "SELECT nucleo_lab.verify_presence($1,$2,$3,$4,$5,$6,$7)",
                proof.version, proof.kid, proof.actor_id, proof.chat_id,
                proof.timestamp, proof.nonce, proof.signature,
            )
            assert not await admin.fetchval(
                "SELECT pg_try_advisory_xact_lock(80307,hashtext('123/701'))"
            )
        new = PresenceSigner("restore-v2", b"z" * 32)
        async with admin.acquire() as conn, conn.transaction():
            await conn.execute(
                "INSERT INTO nucleo_lab.presence_keys(kid,actor_id,material) VALUES($1,123,$2)",
                new.kid, new.key,
            )
            assert not await admin.fetchval("SELECT pg_try_advisory_xact_lock(80308::bigint)")
        await PostgresDecisionLog(restored.pools["core"]).registrar({"type": "lab.restore"})
        assert (await audit.head()).seq == checkpoint.seq + 1
        assert await audit.verificar_cadena(checkpoint)
    finally:
        await restored.close()
        await control.execute(f'DROP DATABASE IF EXISTS "{target}" WITH (FORCE)')
        await control.close()


async def physical_tool(container: str, *args: str) -> str:
    proc = await asyncio.create_subprocess_exec(
        "docker", "exec", "--user", "postgres", container, *args,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=90)
    except TimeoutError:
        proc.kill()
        await proc.wait()
        raise
    assert proc.returncode == 0, stderr.decode()
    return stdout.decode().strip()


async def test_p1_physical_restore_ci(lab: Lab) -> None:
    # Physical backup is deliberately restricted to the disposable CI service.
    container = os.environ.get("NUCLEO_TEST_PG_CONTAINER")
    if os.environ.get("GITHUB_ACTIONS") != "true" or not container:
        pytest.skip("Respaldo físico reservado al servicio efímero de CI")
    source = lab.settings.pg_database
    assert source.startswith("nucleo_test_")
    approval, _, _ = await approved(lab)
    owner = lab.pools["postgres"]
    await owner.execute("UPDATE nucleo_lab.human_clock SET last_seen=now()-interval '10 seconds'")
    stamp = int(await owner.fetchval("SELECT extract(epoch FROM clock_timestamp())")) - 2
    proof = lab.presence_signer.sign(123, 123, stamp, 901)
    assert await ApprovalQueue(lab.pools["policy"]).note_activity(proof)
    log = PostgresDecisionLog(lab.pools["audit"])
    checkpoint = await log.head()
    assert checkpoint.seq > 0 and await log.verificar_cadena(checkpoint)
    root = await physical_tool(container, "mktemp", "-d", "/tmp/nucleo-p1b-physical.XXXXXXXX")
    assert root.startswith("/tmp/nucleo-p1b-physical.") and "/" not in root.removeprefix("/tmp/nucleo-p1b-physical.")
    data, socket = root + "/data", root + "/socket"
    started = False
    try:
        await physical_tool(container, "mkdir", socket)
        await physical_tool(
            container, "pg_basebackup", "-h", "/var/run/postgresql", "-p", "5432",
            "-U", "postgres", "--no-password", "-D", data, "-Fp", "-Xs", "-c", "fast",
        )
        await physical_tool(container, "pg_verifybackup", data)
        await physical_tool(
            container, "pg_ctl", "-D", data, "-l", root + "/restore.log",
            "-o", f"-p 55433 -h '' -k {socket}", "-w", "start",
        )
        started = True
        sql = (
            "SELECT (SELECT version_num FROM alembic_version_nucleo_lab),"
            "(SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id="
            f"'{approval}'::uuid),"
            "(SELECT count(*) FROM nucleo_lab.presence_receipts WHERE nonce=901 AND confirmed),"
            "(SELECT log_seq FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1),"
            "(SELECT entry_hash FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1)"
        )
        result = await physical_tool(
            container, "psql", "-XAt", "-v", "ON_ERROR_STOP=1", "--no-password",
            "-h", socket, "-p", "55433", "-U", "postgres", "-d", source, "-c", sql,
        )
        assert result == f"0006_p1_presence|APPROVED|1|{checkpoint.seq}|{checkpoint.hash}"
    finally:
        if started:
            await physical_tool(container, "pg_ctl", "-D", data, "-m", "fast", "-w", "stop")
        await physical_tool(container, "rm", "-rf", "--", root)
