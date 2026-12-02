import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from adapters.bala_http import BalaHTTP
from adapters.checkpoints import GistWitness, GitWitness, anchor_file
from adapters.llm_router import LLMRouter
from interfaces.ports import Effect, Head


async def test_bala_post_unico_y_get_reintenta() -> None:
    seen: list[str] = []
    effect = Effect(uuid4(), "laboratorio/uno", 3, 2, {}, "f" * 64)

    def route(request: httpx.Request) -> httpx.Response:
        seen.append(request.method)
        if request.method == "POST":
            assert request.headers["Idempotency-Key"] == effect.effect_key
            raise httpx.ReadTimeout("recepción incierta", request=request)
        assert "laboratorio%2Funo" in str(request.url)
        if len(seen) == 2:
            return httpx.Response(503)
        return httpx.Response(200, json={"status": "CONFIRMED"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(route), base_url="http://test") as c:
        bala = BalaHTTP(c, "/lab/execute", "/lab/receipts/{effect_key}")
        assert await bala.execute(effect) is None
        assert await bala.receipt(effect) == {"status": "CONFIRMED"}
    assert seen == ["POST", "GET", "GET"]


@dataclass
class Model:
    answer: Callable[[], Awaitable[str]]

    async def generate(self, prompt: str) -> str:
        return await self.answer()


async def test_llm_escalamiento_especulativo() -> None:
    cancelled = asyncio.Event()

    async def slow() -> str:
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()
        return "a"

    async def quick() -> str:
        return "b"

    router = LLMRouter((Model(slow), Model(quick), Model(quick)), str.isalpha, speculate_after=0.01)
    assert await asyncio.wait_for(router.generate("p"), 1) == "b"
    assert cancelled.is_set()


async def test_anclajes_git_local_y_gist_simulado(tmp_path: Path) -> None:
    repo, clone = tmp_path / "origin.git", tmp_path / "clone"
    head = Head(1, "a" * 64)
    name, body = anchor_file(head)
    clone.mkdir()
    git = GitWitness(clone)
    await git._git("init", "-b", "main")
    await git._git("config", "user.email", "lab@localhost")
    await git._git("config", "user.name", "Lab")
    await git._git("init", "--bare", str(repo))
    await git._git("remote", "add", "origin", str(repo))
    await git.put(head)
    await git.put(head)
    assert await git._git("show", "origin/main:" + name) == body
    assert (await git._git("rev-list", "--count", "origin/main")).strip() == "1"

    state: dict[str, dict[str, str]] = {}
    calls: list[str] = []

    def route(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        if request.method == "PATCH":
            state[name] = {"content": body}
            assert request.url.path == "/gists/abc"
            assert name.encode() in request.content
        return httpx.Response(200, json={"public": True, "files": state})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(route), base_url="https://test"
    ) as c:
        gist = GistWitness(c, "abc")
        await gist.put(head)
        await gist.put(head)
    assert calls == ["GET", "PATCH", "GET"]


def test_cantidad_de_tiers() -> None:
    with pytest.raises(ValueError, match="demora"):

        async def quick() -> str:
            return "b"

        m = Model(quick)
        LLMRouter((m, m, m), str.isalpha, speculate_after=0)
