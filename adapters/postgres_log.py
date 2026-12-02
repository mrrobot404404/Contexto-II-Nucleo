from datetime import UTC, datetime

from asyncpg import Connection, Pool

from adapters.postgres_common import LOG_LOCK, exclusive
from core.data import Document, canonical, sha256
from interfaces.ports import Head

GENESIS = Head(0, "0" * 64)


def entry_hash(seq: int, prev: str, payload_hash: str, at: datetime) -> str:
    return sha256(
        canonical(
            {
                "seq": seq,
                "prev_hash": prev,
                "payload_hash": payload_hash,
                "at": at.astimezone(UTC).isoformat(timespec="microseconds"),
            }
        )
    )


async def append_in(conn: Connection, evento: Document) -> str:
    text = canonical(evento)
    payload_hash = sha256(text)
    await exclusive(conn, LOG_LOCK)
    head = await conn.fetchrow(
        "SELECT log_seq,entry_hash FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1"
    )
    seq, prev = (
        (GENESIS.seq + 1, GENESIS.hash)
        if head is None
        else (head["log_seq"] + 1, head["entry_hash"])
    )
    now = datetime.now(UTC)
    digest = entry_hash(seq, prev, payload_hash, now)
    await conn.execute(
        """INSERT INTO nucleo_lab.decision_log
           (log_seq,event_text,payload_hash,prev_hash,entry_hash,creado_en)
           VALUES ($1,$2,$3,$4,$5,$6)""",
        seq,
        text,
        payload_hash,
        prev,
        digest,
        now,
    )
    return digest


class PostgresDecisionLog:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def registrar(self, evento: Document) -> str:
        async with self.pool.acquire() as conn, conn.transaction():
            return await append_in(conn, evento)

    async def head(self) -> Head:
        row = await self.pool.fetchrow(
            "SELECT log_seq,entry_hash FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1"
        )
        return GENESIS if row is None else Head(row["log_seq"], row["entry_hash"])

    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool:
        head = GENESIS
        found = checkpoint is None or checkpoint == GENESIS
        async with self.pool.acquire() as conn, conn.transaction(readonly=True):
            async for row in conn.cursor("SELECT * FROM nucleo_lab.decision_log ORDER BY log_seq"):
                seq = head.seq + 1
                payload_hash = sha256(row["event_text"])
                digest = entry_hash(seq, head.hash, payload_hash, row["creado_en"])
                if (seq, head.hash, payload_hash, digest) != (
                    row["log_seq"],
                    row["prev_hash"],
                    row["payload_hash"],
                    row["entry_hash"],
                ):
                    return False
                head = Head(seq, digest)
                found = found or head == checkpoint
        return found
