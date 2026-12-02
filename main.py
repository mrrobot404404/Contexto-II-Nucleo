from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import asyncpg
from fastapi import FastAPI

from adapters.checkpoints import Checkpoints
from adapters.postgres_budget import PostgresBudget
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_store import PostgresStore
from api import admin, intake
from config.lab import LAB_TRANSITIONS
from config.settings import Settings
from validators.schema import Schema202012

SCHEMAS = Path(__file__).resolve().parent / "schemas"


def configure_app(pool: asyncpg.Pool, settings: Settings) -> FastAPI:
    bus = Schema202012(SCHEMAS / "event-bus.schema.json")
    store = PostgresStore(pool, LAB_TRANSITIONS, bus)
    intake_token, admin_token = settings.secret("intake"), settings.secret("admin")
    if intake_token == admin_token:
        raise ValueError("Intake y administración requieren credenciales distintas")
    app = FastAPI(title="Contexto II — El Núcleo", version="0.5.0-lab")
    app.include_router(
        intake.make_router(
            store,
            PostgresBudget(pool),
            Schema202012(SCHEMAS / "intake.lab.schema.json"),
            bus,
            intake_token,
            settings.producer_id,
        )
    )
    app.include_router(
        admin.make_router(store, PostgresDecisionLog(pool), Checkpoints(pool), admin_token)
    )
    return app


def create_app() -> FastAPI:
    settings = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with asyncpg.create_pool(settings.pg_url("core"), min_size=1, max_size=8) as pool:
            app.mount("/", configure_app(pool, settings))
            yield

    return FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
