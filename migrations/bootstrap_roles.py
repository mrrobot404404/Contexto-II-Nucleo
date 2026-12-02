import asyncio

import asyncpg

from config.secrets import ROLES
from config.settings import Settings


async def bootstrap(settings: Settings) -> None:
    passwords = {role: settings.secret(role) for role in ROLES}
    if len(set(passwords.values()) | {settings.secret("postgres")}) != len(ROLES) + 1:
        raise ValueError("Cada identidad debe tener su propio secreto")
    conn = await asyncpg.connect(settings.pg_url("postgres"))
    try:
        async with conn.transaction():
            for role, password in passwords.items():
                existing = await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname=$1", role)
                if existing:
                    # La rotación es una operación explícita.
                    test = await asyncpg.connect(settings.pg_url(role))
                    await test.close()
                    continue
                literal = await conn.fetchval("SELECT quote_literal($1::text)", password)
                await conn.execute(
                    f'CREATE ROLE "{role}" LOGIN NOINHERIT NOSUPERUSER NOCREATEDB '
                    f"NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD {literal}"
                )
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(bootstrap(Settings()))
