from uuid import UUID

from asyncpg import Connection

PAUSE_LOCK = 80211
POLICY_LOCK = 80212
LOG_LOCK = 80213
TASK_LOCK = 80301
EVENT_LOCK = 80302
BUDGET_PROJECT_LOCK = 80303
BUDGET_ACTION_LOCK = 80304


async def lock(conn: Connection, namespace: int, key: UUID) -> None:
    await conn.execute(
        "SELECT pg_advisory_xact_lock($1::integer, hashtext($2))", namespace, str(key)
    )


async def shared(conn: Connection, key: int) -> None:
    await conn.execute("SELECT pg_advisory_xact_lock_shared($1::bigint)", key)


async def exclusive(conn: Connection, key: int) -> None:
    await conn.execute("SELECT pg_advisory_xact_lock($1::bigint)", key)


async def paused(conn: Connection) -> bool:
    return (
        await conn.fetchval("SELECT COALESCE(bool_or(paused), TRUE) FROM nucleo_lab.mandates")
        is True
    )


async def policy_version(conn: Connection) -> int:
    version = await conn.fetchval("SELECT max(version) FROM nucleo_lab.policy_versions")
    if type(version) is not int:
        raise RuntimeError("No existe política activa")
    return version
