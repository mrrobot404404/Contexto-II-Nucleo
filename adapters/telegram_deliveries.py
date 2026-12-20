"""PostgreSQL ledger for Telegram delivery. No Telegram credentials or message bodies."""
from __future__ import annotations

from datetime import timedelta
from uuid import UUID

from asyncpg import Pool


class Deliveries:
    def __init__(self, pool: Pool, recipient: int) -> None:
        self.pool = pool
        self.recipient = recipient

    async def recover(self) -> None:
        await self.pool.execute(
            """UPDATE nucleo_lab.telegram_deliveries SET status='UNKNOWN',lease_until=NULL,
               reason_code='LEASE_EXPIRED',updated_at=clock_timestamp()
               WHERE recipient=$1 AND status='IN_FLIGHT' AND lease_until<=clock_timestamp()""",
            self.recipient,
        )

    async def claim(self, key: str, manual: int | None = None) -> tuple[int, int] | None:
        async with self.pool.acquire() as conn, conn.transaction():
            await conn.execute(
                """INSERT INTO nucleo_lab.telegram_deliveries(recipient,delivery_key,manual_update)
                   VALUES($1,$2,$3) ON CONFLICT DO NOTHING""", self.recipient, key, manual,
            )
            if manual is not None:
                await conn.execute(
                    """UPDATE nucleo_lab.telegram_deliveries SET status='PENDING',attempts=0,
                       next_attempt_at=clock_timestamp(),manual_update=$3,message_id=NULL
                       WHERE recipient=$1 AND delivery_key=$2 AND status IN ('UNKNOWN','FAILED','SENT')
                       AND (manual_update IS NULL OR manual_update < $3)""", self.recipient, key, manual,
                )
            row = await conn.fetchrow(
                """UPDATE nucleo_lab.telegram_deliveries SET status='IN_FLIGHT',
                   attempts=attempts+1,fence=fence+1,updated_at=clock_timestamp(),reason_code=NULL,
                   lease_until=clock_timestamp()+interval '90 seconds'
                   WHERE recipient=$1 AND delivery_key=$2 AND status='PENDING'
                   AND next_attempt_at<=clock_timestamp() RETURNING fence,attempts""",
                self.recipient, key,
            )
            return (row["fence"], row["attempts"]) if row else None

    async def finish(self, key: str, fence: int, status: str, reason: str | None = None,
                     delay: float = 0, message_id: int | None = None) -> bool:
        result = await self.pool.execute(
            """UPDATE nucleo_lab.telegram_deliveries SET status=$4,reason_code=$5,
               next_attempt_at=clock_timestamp()+$6::interval,message_id=$7,lease_until=NULL,
               updated_at=clock_timestamp() WHERE recipient=$1 AND delivery_key=$2
               AND fence=$3 AND status='IN_FLIGHT' AND lease_until>clock_timestamp()""",
            self.recipient, key, fence, status, reason, timedelta(seconds=delay), message_id,
        )
        return bool(result == "UPDATE 1")

    async def status(self, key: str) -> str | None:
        value = await self.pool.fetchval(
            """SELECT status FROM nucleo_lab.telegram_deliveries
               WHERE recipient=$1 AND delivery_key=$2""", self.recipient, key,
        )
        return str(value) if value else None

    async def unknown_count(self) -> int:
        return int(await self.pool.fetchval(
            """SELECT count(*) FROM nucleo_lab.telegram_deliveries
               WHERE recipient=$1 AND status='UNKNOWN'""", self.recipient,
        ))

    async def can_notify(self, approval_id: UUID, digest: str) -> bool:
        return bool(await self.pool.fetchval(
            "SELECT nucleo_lab.can_notify($1,$2)", approval_id, digest,
        ))

    async def offset(self) -> int:
        return int(await self.pool.fetchval(
            "SELECT next_offset FROM nucleo_lab.telegram_cursor WHERE recipient=$1",
            self.recipient,
        ) or 0)

    async def advance(self, offset: int) -> None:
        await self.pool.execute(
            """INSERT INTO nucleo_lab.telegram_cursor VALUES($1,$2)
               ON CONFLICT(recipient) DO UPDATE SET next_offset=greatest(
                   nucleo_lab.telegram_cursor.next_offset,excluded.next_offset)""",
            self.recipient, offset,
        )
