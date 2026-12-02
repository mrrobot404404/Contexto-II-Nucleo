import asyncio

from alembic import context
from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import create_async_engine

from config.settings import Settings


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, version_table="alembic_version_nucleo_lab")
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    if context.is_offline_mode():
        raise RuntimeError("La migración de laboratorio requiere una conexión PostgreSQL")
    engine = create_async_engine(
        Settings().pg_url("postgres", sqlalchemy=True), poolclass=pool.NullPool
    )
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


asyncio.run(main())
