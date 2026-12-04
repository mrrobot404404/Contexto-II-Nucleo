from __future__ import annotations

import asyncio
import os
import secrets
import sys
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import asyncpg
import pytest_asyncio

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_budget import PostgresBudget
from adapters.postgres_execution import Lease, PostgresExecution, PostgresPolicy
from adapters.postgres_store import PostgresStore
from config.lab import LAB_TRANSITIONS
from config.policy import load_permissions
from config.secrets import ROLES
from config.settings import Settings
from core.approval import ApprovalState
from core.approval_signature import ApprovalProof, sign_approval
from core.data import Document, canonical, sha256
from core.fsm import State
from core.permissions import Principal
from core.presence_signature import PresenceSigner
from core.reservas import ReservaTipo
from main import SCHEMAS
from tests.fixtures import create_request
from validators.schema import Schema202012


class TestSignedQueue(ApprovalQueue):
    __test__ = False

    def __init__(self, pool: asyncpg.Pool, key: bytes) -> None:
        super().__init__(pool)
        self.key = key

    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str,
        attempt_id: UUID | None = None, proof: ApprovalProof | None = None,
    ) -> ApprovalState:
        attempt = attempt_id or uuid4()
        if proof is None:
            timestamp = await self.signature_timestamp(attempt)
            if timestamp is None:
                timestamp = int(datetime.now(UTC).timestamp())
            proof = sign_approval(self.key, approval_id, expected_hash, decision.value,
                                  actor, attempt, timestamp)
        return await super().decide(approval_id, expected_hash, decision, actor, attempt, proof)


class Lab:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.pools: dict[str, asyncpg.Pool] = {}
        self.project = uuid4()
        self.signing_key = secrets.token_bytes(32)
        self.presence_signer = PresenceSigner("lab-v1", secrets.token_bytes(32))
        self.permissions = load_permissions(Path("config/permissions.yaml"))
        self.principal = Principal(settings.producer_id, "core")
        self.bus = Schema202012(SCHEMAS / "event-bus.schema.json")

    async def connect(self) -> None:
        for name in ("postgres", *ROLES):
            self.pools[name] = await asyncpg.create_pool(
                self.settings.pg_url(name),
                min_size=1,
                max_size=5,
            )
            assert await self.pools[name].fetchval("SELECT current_user") == name

    async def close(self) -> None:
        await asyncio.gather(*(pool.close() for pool in self.pools.values()))
        self.pools.clear()

    async def reconnect(self) -> None:
        await self.close()
        await self.connect()

    def signed_queue(self) -> ApprovalQueue:
        return TestSignedQueue(self.pools["policy"], self.signing_key)

    @property
    def store(self) -> PostgresStore:
        return PostgresStore(self.pools["core"], LAB_TRANSITIONS, self.bus)

    @property
    def budget(self) -> PostgresBudget:
        return PostgresBudget(self.pools["core"])

    @property
    def execution(self) -> PostgresExecution:
        return PostgresExecution(self.pools["executor"], self.permissions)

    async def seed(self) -> None:
        await self.pools["postgres"].execute(
            "INSERT INTO nucleo_lab.approval_signing_key VALUES(true,$1)", self.signing_key,
        )
        await self.pools["postgres"].execute(
            "INSERT INTO nucleo_lab.presence_operator VALUES(true,123)",
        )
        await self.pools["postgres"].execute(
            "INSERT INTO nucleo_lab.presence_keys(kid,actor_id,material) VALUES($1,123,$2)",
            self.presence_signer.kid, self.presence_signer.key,
        )
        await self.pools["postgres"].execute(
            "INSERT INTO nucleo_lab.projects VALUES ($1,'Lab','Pruebas','active',300,50)",
            self.project,
        )

    async def task(self, target: State = State.CREATED) -> tuple[UUID, Document]:
        request = create_request(self.project)
        self.bus.validate(request["event"])
        added = await self.store.submit(request, ReservaTipo.NINGUNA)
        path = (State.CREATED, State.READY, State.ASSIGNED, State.RUNNING, State.VERIFYING)
        for new in path[1 : path.index(target) + 1]:
            prior = await self.store.get(added.task_id)
            assert prior is not None
            assert await self.store.transition(added.task_id, prior, new, "LAB", "Preparación")
        return added.task_id, request

    async def action(self, task: UUID, cost: int = 0) -> tuple[UUID, Document, UUID | None]:
        action_id, effect_key = uuid4(), str(uuid4())
        payload = {"message": "registro local"}
        digest = sha256(canonical(payload))
        await self.pools["core"].execute(
            """INSERT INTO nucleo_lab.actions
               (action_id,task_id,capability,effect_key,cost_ceiling,payload_hash)
               VALUES ($1,$2,'lab.record',$3,$4,$5)""",
            action_id,
            task,
            effect_key,
            cost,
            digest,
        )
        await PostgresPolicy(self.pools["policy"]).authorize(action_id, 1, digest)
        reservation = (
            await self.budget.reservar(self.project, cost, action_id, task_id=task)
            if (cost)
            else None
        )
        return action_id, payload, reservation

    async def lease(self, task: UUID, worker: str = "worker", *, reconcile: bool = False) -> Lease:
        return await self.execution.acquire(task, worker, timedelta(minutes=1), reconcile=reconcile)

    async def expire(self, lease: Lease) -> None:
        await self.pools["postgres"].execute(
            """UPDATE nucleo_lab.task_attempts SET lease_until=clock_timestamp()-interval '1 second'
               WHERE task_id=$1 AND fence=$2""",
            lease.task_id,
            lease.fence,
        )

    async def inject(self, table: str, operation: str = "INSERT") -> None:
        await self.pools["postgres"].execute(f"""
            CREATE FUNCTION nucleo_lab.inject_fault() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'fallo de prueba'; END;
            $$;
            CREATE TRIGGER test_fault BEFORE {operation} ON nucleo_lab.{table}
            FOR EACH ROW EXECUTE FUNCTION nucleo_lab.inject_fault();
        """)

    async def recover(self, table: str) -> None:
        await self.pools["postgres"].execute(f"""
            DROP TRIGGER test_fault ON nucleo_lab.{table};
            DROP FUNCTION nucleo_lab.inject_fault();
        """)


@pytest_asyncio.fixture
async def lab() -> AsyncIterator[Lab]:
    base = Settings()
    name = f"nucleo_test_{uuid4().hex}"
    admin = await asyncpg.connect(base.pg_url("postgres"))
    try:
        await admin.execute(f'CREATE DATABASE "{name}"')
        settings = base.model_copy(update={"pg_database": name})
        environment = {**os.environ, "NUCLEO_PG_DATABASE": name}
        fixture = Lab(settings)
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "alembic",
                "upgrade",
                "head",
                env=environment,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            assert proc.returncode == 0, stderr.decode()
            await fixture.connect()
            await fixture.seed()
            yield fixture
        finally:
            await fixture.close()
            await admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    finally:
        await admin.close()
