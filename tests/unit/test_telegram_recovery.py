import asyncio
from collections.abc import Callable

import asyncpg
import httpx
import pytest

from adapters.telegram_approval import (
    Gateway,
    PollState,
    RetryableSend,
    TelegramAPI,
    TelegramConfigurationError,
    TelegramUnavailable,
    poll_once,
    supervise,
    transient_database_error,
)
from core.data import Document
from tests.unit.test_telegram_approval import FakeAPI, FakeQueue


async def test_reconnect_and_reset_backoff() -> None:
    calls = 0
    delays: list[float] = []

    async def session(healthy: Callable[[], None]) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise asyncpg.ConnectionDoesNotExistError("synthetic")
        if calls == 2:
            raise OSError("synthetic")
        if calls == 3:
            healthy()
            raise TelegramUnavailable("synthetic")
        raise asyncio.CancelledError

    async def sleep(delay: float) -> None:
        delays.append(delay)

    with pytest.raises(asyncio.CancelledError):
        await supervise(session, sleep, lambda: 0.0)
    assert calls == 4
    assert delays == [2.0, 4.0, 2.0]


@pytest.mark.parametrize("error", [ValueError("config"), TelegramConfigurationError("config")])
async def test_permanent_failure_stops(error: Exception) -> None:
    async def session(healthy: Callable[[], None]) -> None:
        raise error

    async def sleep(delay: float) -> None:
        pytest.fail("Permanent failure must not be retried")

    with pytest.raises(type(error)):
        await supervise(session, sleep)


def test_database_failure_classification() -> None:
    assert transient_database_error(asyncpg.ConnectionDoesNotExistError("synthetic"))
    assert not transient_database_error(asyncpg.InvalidPasswordError("synthetic"))
    assert not transient_database_error(asyncpg.UndefinedTableError("synthetic"))


async def test_offset_advances_only_after_success() -> None:
    class Updates(FakeAPI):
        async def call(self, method: str, payload: Document) -> object:
            if method == "getUpdates":
                return [{"update_id": 7}, {"update_id": 8}]
            return await super().call(method, payload)

    class Interrupted(Gateway):
        async def handle(self, update: Document) -> None:
            if update["update_id"] == 8:
                raise OSError("synthetic")

    api = Updates()
    gateway = Interrupted(FakeQueue(), api, 123, b"k" * 32)
    state = PollState()
    with pytest.raises(OSError):
        await poll_once(gateway, api, state)
    assert state.offset == 8


@pytest.mark.parametrize(("status", "error"), [
    (429, RetryableSend), (503, TelegramUnavailable), (401, TelegramConfigurationError),
])
async def test_http_delivery_failure_classification(status: int, error: type[Exception]) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"ok": False, "parameters": {"retry_after": 123}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        api = TelegramAPI(client, "synthetic")
        with pytest.raises(error) as caught:
            await api.call("sendMessage", {})
    assert type(caught.value) is error
    if isinstance(caught.value, RetryableSend):
        assert caught.value.delay == 123


@pytest.mark.parametrize(("header", "body", "expected"), [
    ("120", 30, 120),
    ("invalid", 30, 30),
    ("invalid", -1, 0),
    ("86400", 1, 86400),
    ("86401", 1, 86400),
    ("9" * 400, 1, 86400),
    ("", 999999999999999, 86400),
])
async def test_retry_after_bounds(header: str, body: int, expected: int) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429, headers={"Retry-After": header}, json={"parameters": {"retry_after": body}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(RetryableSend) as caught:
            await TelegramAPI(client, "synthetic").call("sendMessage", {})
    assert caught.value.delay == expected
