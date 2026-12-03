"""Gateway opt-in de laboratorio; sin llamadas Telegram al importar el módulo."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import hmac
import os
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol, cast
from uuid import UUID

import asyncpg
import httpx

from adapters.postgres_approval import Approval, ApprovalQueue
from config.settings import Settings
from core.approval import ApprovalState
from core.data import Conflict, Document


class Queue(Protocol):
    async def get(self, approval_id: UUID) -> Approval | None: ...
    async def pending(self) -> list[Approval]: ...
    async def expire_due(self) -> int: ...
    async def digest(self) -> dict[str, int]: ...
    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str
    ) -> ApprovalState: ...


class Presence(Protocol):
    async def note_activity(self, at: datetime) -> bool: ...
    async def notices(self) -> list[tuple[UUID, str]]: ...
    async def mark_notice(self, approval_id: UUID) -> None: ...


class Transport(Protocol):
    async def call(self, method: str, payload: Document) -> object: ...


class TelegramUnavailable(RuntimeError):
    """Transporte no confirmado, sin detalles de credenciales."""


class TelegramConfigurationError(RuntimeError):
    """Fallo permanente; detener en vez de reintentar indefinidamente."""


class TelegramAPI:
    def __init__(self, client: httpx.AsyncClient, token: str) -> None:
        self.client = client
        self.token = token

    async def call(self, method: str, payload: Document) -> object:
        try:
            response = await self.client.post(
                f"https://api.telegram.org/bot{self.token}/{method}", json=payload
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or data.get("ok") is not True:
                raise ValueError("Respuesta Telegram no válida")
            return data.get("result")
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status not in (408, 429) and status < 500:
                raise TelegramConfigurationError("Telegram rechazó la operación") from None
            raise TelegramUnavailable("Operación Telegram no confirmada") from None
        except (httpx.TransportError, ValueError):
            # No exponer URL ni token en excepciones o logs.
            raise TelegramUnavailable("Operación Telegram no confirmada") from None


class Gateway:
    def __init__(
        self, queue: Queue, transport: Transport, user_id: int, key: bytes,
        presence: Presence | None = None,
    ) -> None:
        if user_id <= 0 or len(key) < 32:
            raise ValueError("Se requiere usuario autorizado y clave de al menos 32 bytes")
        self.queue = queue
        self.transport = transport
        self.user_id = user_id
        self.key = key
        self.presence = presence
        self.sent: set[tuple[UUID, str]] = set()

    def callback(self, item: Approval, decision: ApprovalState) -> str:
        code = {ApprovalState.APPROVED: "A", ApprovalState.REJECTED: "R"}[decision]
        body = f"v1:{self.user_id}:{code}:{item.id.hex}:{item.payload_hash}".encode()
        tag = base64.urlsafe_b64encode(hmac.digest(self.key, body, hashlib.sha256)[:16])
        return code + item.id.hex + tag.decode().rstrip("=")

    async def send(self, text: str, **fields: object) -> None:
        await self.transport.call("sendMessage", {"chat_id": self.user_id, "text": text, **fields})

    async def notify(self) -> None:
        if self.presence is not None:
            for approval_id, notice in await self.presence.notices():
                await self.send(notice)
                await self.presence.mark_notice(approval_id)
        await self.queue.expire_due()
        pending = await self.queue.pending()
        active = {(item.id, item.payload_hash) for item in pending}
        self.sent.intersection_update(active)
        for item in pending:
            identity = (item.id, item.payload_hash)
            if identity in self.sent:
                continue
            try:
                payload = item.checked_payload()
            except Conflict:
                await self.send(f"Solicitud {item.id}: integridad inválida. Sin botones.")
                self.sent.add(identity)
                continue
            text = (
                f"Solicitud LAB {item.id}\nVence: {item.expires_at.isoformat()}\n"
                f"SHA-256: {item.payload_hash}\nPayload exacto:\n{payload}"
            )
            # No autorizar payload truncado ni enviar documentos demasiado extensos.
            if len(text.encode("utf-16-le")) // 2 > 4000:
                await self.send(f"Solicitud {item.id}: revisar localmente; payload demasiado largo.")
            else:
                await self.send(
                    text,
                    reply_markup={"inline_keyboard": [[
                        {"text": "Aprobar", "callback_data": self.callback(
                            item, ApprovalState.APPROVED)},
                        {"text": "Rechazar", "callback_data": self.callback(
                            item, ApprovalState.REJECTED)},
                    ]]},
                )
            self.sent.add(identity)

    def authorized(self, sender: object, chat: object) -> bool:
        return (
            isinstance(sender, dict) and isinstance(chat, dict)
            and type(sender.get("id")) is int and sender["id"] == self.user_id
            and sender.get("is_bot") is not True
            and type(chat.get("id")) is int and chat["id"] == self.user_id
            and chat.get("type") == "private"
        )

    async def handle(self, update: Document) -> None:
        query = update.get("callback_query")
        if isinstance(query, dict):
            message = query.get("message")
            if not isinstance(message, dict) or not self.authorized(
                query.get("from"), message.get("chat")
            ):
                return
            callback_id, data = query.get("id"), query.get("data")
            if not isinstance(callback_id, str) or not isinstance(data, str):
                return
            result = "Solicitud no aplicada"
            try:
                if len(data) != 55 or data[0] not in "AR" or not data.isascii():
                    raise ValueError("Callback inválido")
                item = await self.queue.get(UUID(hex=data[1:33]))
                decision = ApprovalState.APPROVED if data[0] == "A" else ApprovalState.REJECTED
                if item is None or not hmac.compare_digest(data, self.callback(item, decision)):
                    raise ValueError("Callback no coincide")
                state = await self.queue.decide(
                    item.id, item.payload_hash, decision, f"telegram:{self.user_id}"
                )
                result = f"Solicitud {state.value}. No implica ejecución."
            except (Conflict, ValueError):
                result = "Solicitud inválida, modificada o no aplicable."
            await self.transport.call(
                "answerCallbackQuery", {"callback_query_id": callback_id, "text": result}
            )
            await self.send(result)
            return
        message = update.get("message")
        if not isinstance(message, dict) or not self.authorized(
            message.get("from"), message.get("chat")
        ):
            return
        command = message.get("text")
        stamp = message.get("date")
        if self.presence is not None and type(stamp) is int and 0 < stamp < 4_102_444_800:
            await self.presence.note_activity(datetime.fromtimestamp(stamp, UTC))
        if command == "/present":
            await self.send("Presencia LAB recibida; las solicitudes deben revalidarse.")
            return
        if command in ("/status", "/digest"):
            await self.queue.expire_due()
            counts = await self.queue.digest()
            summary = "\n".join(f"{state.value}: {counts.get(state.value, 0)}"
                                for state in ApprovalState)
            await self.send("LAB — pendientes actuales y resoluciones de hoy:\n" + summary)
        elif command == "/pending":
            self.sent.clear()
            await self.notify()


@dataclass
class PollState:
    # Solo continuidad dentro del proceso: persistencia entre reinicios es P2 pendiente.
    offset: int = 0
    sent: set[tuple[UUID, str]] = field(default_factory=set)


def transient_database_error(exc: BaseException) -> bool:
    if isinstance(exc, (OSError, TimeoutError, asyncpg.PostgresConnectionError)):
        return True
    if isinstance(exc, asyncpg.PostgresError):
        code = getattr(exc, "sqlstate", None)
        return isinstance(code, str) and (
            code.startswith("08") or code in {"57P01", "57P02", "57P03", "53300"}
        )
    return False


async def poll_once(gateway: Gateway, api: Transport, state: PollState) -> None:
    await gateway.notify()
    updates = await api.call("getUpdates", {
        "offset": state.offset, "timeout": 15,
        "allowed_updates": ["message", "callback_query"],
    })
    if not isinstance(updates, list):
        raise TelegramUnavailable("Actualizaciones inválidas")
    for update in updates:
        if isinstance(update, dict) and type(update.get("update_id")) is int:
            update_id = int(update["update_id"])
            if update_id < state.offset:
                continue
            await gateway.handle(cast(Document, update))
            # Solo avanzar tras procesar la actualización.
            state.offset = update_id + 1


async def supervise(
    session: Callable[[Callable[[], None]], Awaitable[None]],
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    jitter: Callable[[], float] = random.random,
) -> None:
    failures = 0
    def healthy() -> None:
        nonlocal failures
        failures = 0

    while True:
        try:
            await session(healthy)
            healthy()
        except Exception as exc:
            if not (transient_database_error(exc) or isinstance(exc, TelegramUnavailable)):
                raise
            failures = min(failures + 1, 6)
            delay = min(60.0, 2.0 ** failures * (1.0 + jitter() * 0.25))
            await sleep(delay)


async def run() -> None:
    settings = Settings()
    user_id = int(os.environ["NUCLEO_TELEGRAM_USER_ID"])
    token = settings.secret("telegram-token")
    key = settings.secret("telegram-callback-key").encode()
    pg_url = settings.pg_url("policy")
    state = PollState()

    async def session(healthy: Callable[[], None]) -> None:
        async with asyncpg.create_pool(pg_url, min_size=1, max_size=2, timeout=10) as pool:
            async with httpx.AsyncClient(timeout=40, trust_env=False) as client:
                api = TelegramAPI(client, token)
                queue = ApprovalQueue(pool)
                gateway = Gateway(queue, api, user_id, key, presence=queue)
                gateway.sent = state.sent
                while True:
                    await poll_once(gateway, api, state)
                    healthy()

    # El supervisor recrea el pool y cliente al perder la conexión.
    # Un ciclo sano restablece el backoff.
    await supervise(session)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gateway Telegram de laboratorio")
    parser.add_argument("--connect", action="store_true", help="Conexión real, requiere autorización")
    args = parser.parse_args()
    if not args.connect:
        parser.error("Sin --connect no se establece conexión")
    asyncio.run(run())
