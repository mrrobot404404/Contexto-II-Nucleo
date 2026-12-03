"""Gateway opt-in de laboratorio; sin llamadas Telegram al importar el módulo."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import hmac
import os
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
        except (httpx.HTTPError, ValueError):
            # No exponer URL ni token en excepciones o logs.
            raise RuntimeError("Operación Telegram no confirmada") from None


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


async def run() -> None:
    settings = Settings()
    user_id = int(os.environ["NUCLEO_TELEGRAM_USER_ID"])
    token = settings.secret("telegram-token")
    key = settings.secret("telegram-callback-key").encode()
    async with asyncpg.create_pool(settings.pg_url("policy"), min_size=1, max_size=2) as pool:
        async with httpx.AsyncClient(timeout=40, trust_env=False) as client:
            api = TelegramAPI(client, token)
            queue = ApprovalQueue(pool)
            gateway = Gateway(queue, api, user_id, key, presence=queue)
            offset = 0
            while True:
                try:
                    await gateway.notify()
                    updates = await api.call("getUpdates", {
                        "offset": offset, "timeout": 15,
                        "allowed_updates": ["message", "callback_query"],
                    })
                    if not isinstance(updates, list):
                        raise RuntimeError("Actualizaciones inválidas")
                    for update in updates:
                        if isinstance(update, dict) and type(update.get("update_id")) is int:
                            await gateway.handle(cast(Document, update))
                            offset = max(offset, int(update["update_id"]) + 1)
                except RuntimeError:
                    await asyncio.sleep(5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gateway Telegram de laboratorio")
    parser.add_argument("--connect", action="store_true", help="Conexión real, requiere autorización")
    args = parser.parse_args()
    if not args.connect:
        parser.error("Sin --connect no se establece conexión")
    asyncio.run(run())
