from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Protocol

import asyncpg
import httpx

from adapters.postgres_common import exclusive
from adapters.postgres_log import PostgresDecisionLog
from config.settings import Settings
from core.data import canonical
from interfaces.ports import Head

ANCHOR_LOCK = 80214


class Sink(Protocol):
    async def put(self, head: Head) -> None: ...


def anchor_file(head: Head) -> tuple[str, str]:
    if head.seq < 1 or re.fullmatch(r"[a-f0-9]{64}", head.hash) is None:
        raise ValueError("Checkpoint inválido")
    return f"{head.seq}-{head.hash}.json", canonical({"seq": head.seq, "hash": head.hash}) + "\n"


class Checkpoints:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self.pool = pool
        self.log = PostgresDecisionLog(pool)

    async def request(self) -> Head | None:
        head = await self.log.head()
        if not head.seq:
            return None
        if not await self.log.verificar_cadena(head):
            raise ValueError("Cadena inválida")
        await self.pool.execute(
            """INSERT INTO nucleo_lab.review_checkpoints (log_seq,entry_hash)
               VALUES ($1,$2) ON CONFLICT DO NOTHING""",
            head.seq,
            head.hash,
        )
        return head

    async def status(self, head: Head) -> dict[str, bool]:
        rows = await self.pool.fetch(
            "SELECT sink FROM nucleo_lab.audit_anchors WHERE log_seq=$1 AND entry_hash=$2",
            head.seq,
            head.hash,
        )
        acknowledged = {row["sink"] for row in rows}
        return {sink: sink in acknowledged for sink in ("git", "gist")}

    async def replicate(self, git: Sink, gist: Sink) -> dict[int, dict[str, bool]]:
        rows = await self.pool.fetch(
            """
            SELECT c.log_seq,c.entry_hash FROM nucleo_lab.review_checkpoints c
            WHERE (SELECT count(*) FROM nucleo_lab.audit_anchors a
                   WHERE a.log_seq=c.log_seq AND a.entry_hash=c.entry_hash) < 2
            ORDER BY c.log_seq
            """
        )
        status: dict[int, dict[str, bool]] = {}
        for row in rows:
            head = Head(row["log_seq"], row["entry_hash"])
            if not await self.log.verificar_cadena(head):
                raise ValueError("Cadena inválida para el checkpoint")
            result: dict[str, bool] = {}
            async with self.pool.acquire() as conn, conn.transaction():
                await exclusive(conn, ANCHOR_LOCK)
                for name, witness in (("git", git), ("gist", gist)):
                    if await conn.fetchval(
                        """SELECT 1 FROM nucleo_lab.audit_anchors
                           WHERE log_seq=$1 AND entry_hash=$2 AND sink=$3""",
                        head.seq,
                        head.hash,
                        name,
                    ):
                        result[name] = True
                        continue
                    try:
                        await witness.put(head)
                    except (OSError, ValueError, RuntimeError, TimeoutError, httpx.HTTPError):
                        result[name] = False
                        continue
                    await conn.execute(
                        """INSERT INTO nucleo_lab.audit_anchors (log_seq,entry_hash,sink)
                           VALUES ($1,$2,$3)""",
                        head.seq,
                        head.hash,
                        name,
                    )
                    result[name] = True
            status[head.seq] = result
        return status


class GitWitness:
    def __init__(self, private_clone: Path) -> None:
        self.clone = private_clone

    async def _git(self, *arguments: str) -> str:
        proc = await asyncio.create_subprocess_exec(
            "git",
            "-C",
            str(self.clone),
            *arguments,
            env=None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), 20)
        except TimeoutError:
            if proc.returncode is None:
                proc.kill()
            await proc.communicate()
            raise
        if proc.returncode != 0:
            raise RuntimeError(f"Falló git {arguments[0]}")
        return stdout.decode("utf-8")

    async def put(self, head: Head) -> None:
        filename, body = anchor_file(head)
        path = self.clone / filename
        if path.is_symlink():
            raise ValueError("Destino Git no admitido")
        if path.exists() and path.read_text(encoding="utf-8") != body:
            raise ValueError("Checkpoint Git distinto para la misma clave")
        # Respeta un clon exclusivo configurado por el operador con origin privado.
        with path.open("w", encoding="utf-8", newline="\n") as output:
            output.write(body)
        if await self._git("status", "--porcelain", "--", filename):
            await self._git("add", "--", filename)
            await self._git("commit", "--only", "-m", f"Checkpoint {head.seq}", "--", filename)
        await self._git("push", "origin", "HEAD")


class GistWitness:
    def __init__(self, client: httpx.AsyncClient, gist_id: str) -> None:
        if re.fullmatch(r"[a-f0-9]+", gist_id) is None:
            raise ValueError("ID de gist inválido")
        self.client = client
        self.path = f"/gists/{gist_id}"

    async def put(self, head: Head) -> None:
        filename, content = anchor_file(head)
        current = await self.client.get(self.path)
        current.raise_for_status()
        data = current.json()
        if data.get("public") is not True:
            raise ValueError("El gist configurado debe ser público")
        existing = data["files"].get(filename)
        if existing is not None:
            if existing.get("content") != content:
                raise ValueError("Checkpoint Gist distinto para la misma clave")
            return
        result = await self.client.patch(
            self.path, json={"files": {filename: {"content": content}}}
        )
        result.raise_for_status()
        if result.json()["files"].get(filename, {}).get("content") != content:
            raise ValueError("GitHub no confirmó el contenido del anclaje")


async def publish(git_dir: Path, gist_id: str, token_file: Path) -> bool:
    token = token_file.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError("Token Gist vacío")
    async with (
        asyncpg.create_pool(Settings().pg_url("audit"), min_size=1, max_size=2) as pool,
        httpx.AsyncClient(
            base_url="https://api.github.com",
            timeout=15,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        ) as client,
    ):
        status = await Checkpoints(pool).replicate(
            GitWitness(git_dir), GistWitness(client, gist_id)
        )
    print(json.dumps(status, sort_keys=True))
    return all(all(result.values()) for result in status.values())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--git-dir", type=Path, required=True)
    parser.add_argument("--gist-id", required=True)
    parser.add_argument("--gist-token-file", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(
        0 if asyncio.run(publish(args.git_dir, args.gist_id, args.gist_token_file)) else 1
    )
