"""Gateway opt-in de laboratorio; sin llamadas Telegram al importar el módulo."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import hmac
import os
import random
import stat
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol, cast
from uuid import NAMESPACE_URL, UUID, uuid5

import asyncpg
import httpx

from adapters.postgres_approval import Approval, ApprovalQueue
from adapters.telegram_deliveries import Deliveries
from config.settings import Settings
from core.approval import ApprovalState
from core.approval_signature import ApprovalProof, sign_approval
from core.data import Conflict, Document
from core.presence_signature import MAX_BIGINT, PresenceProof, PresenceSigner


class Queue(Protocol):
    async def get(self, approval_id: UUID) -> Approval | None: ...
    async def pending(self) -> list[Approval]: ...
    async def expire_due(self) -> int: ...
    async def digest(self) -> dict[str, int]: ...
    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str,
        attempt_id: UUID | None = None, proof: ApprovalProof | None = None,
    ) -> ApprovalState: ...
    async def signature_timestamp(self, attempt_id: UUID) -> int | None: ...


class Presence(Protocol):
    async def note_activity(self, proof: PresenceProof) -> bool: ...
    async def notices(self) -> list[tuple[UUID, str]]: ...
    async def mark_notice(self, approval_id: UUID) -> None: ...


class Transport(Protocol):
    async def call(self, method: str, payload: Document) -> object: ...


class TelegramUnavailable(RuntimeError):
    """Transporte no confirmado, sin detalles de credenciales."""


class RetryableSend(TelegramUnavailable):
    """El transporte pudo determinar que no se aceptó el mensaje."""

    def __init__(self, delay: float = 0) -> None:
        super().__init__("Envío pendiente")
        self.delay = delay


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
            if status == 429:
                retry_after = exc.response.headers.get("Retry-After", "")
                if not retry_after.isdecimal():
                    try:
                        retry_after = str(exc.response.json()["parameters"]["retry_after"])
                    except (ValueError, TypeError, KeyError):
                        retry_after = ""
                raise RetryableSend(float(retry_after) if retry_after.isdecimal() else 0) from None
            if method == "answerCallbackQuery" and status == 400:
                if "query is too old" in exc.response.text.lower():
                    return None
            if status not in (408, 429) and status < 500:
                raise TelegramConfigurationError("Telegram rechazó la operación") from None
            raise TelegramUnavailable("Operación Telegram no confirmada") from None
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
            raise RetryableSend() from None
        except (httpx.TransportError, ValueError):
            # No exponer URL ni token en excepciones o logs.
            raise TelegramUnavailable("Operación Telegram no confirmada") from None


class Gateway:
    def __init__(
        self, queue: Queue, transport: Transport, user_id: int, key: bytes,
        presence: Presence | None = None, deliveries: Deliveries | None = None,
        signing_key: bytes | None = None,
        presence_signer: PresenceSigner | None = None,
    ) -> None:
        if user_id <= 0 or len(key) < 32:
            raise ValueError("Se requiere usuario autorizado y clave de al menos 32 bytes")
        self.queue = queue
        self.transport = transport
        self.user_id = user_id
        self.key = key
        self.signing_key = signing_key
        if signing_key is not None and (len(signing_key) != 32 or signing_key == key):
            raise ValueError("Clave de aprobación independiente requerida")
        if presence_signer is not None and presence_signer.key in (key, signing_key):
            raise ValueError("Clave de presencia independiente requerida")
        self.presence_signer = presence_signer
        self.presence = presence
        self.deliveries = deliveries
        self.sent: set[tuple[UUID, str]] = set()

    def callback(self, item: Approval, decision: ApprovalState) -> str:
        code = {ApprovalState.APPROVED: "A", ApprovalState.REJECTED: "R"}[decision]
        body = f"v1:{self.user_id}:{code}:{item.id.hex}:{item.payload_hash}".encode()
        tag = base64.urlsafe_b64encode(hmac.digest(self.key, body, hashlib.sha256)[:16])
        return code + item.id.hex + tag.decode().rstrip("=")

    async def send(self, text: str, **fields: object) -> None:
        await self.transport.call("sendMessage", {"chat_id": self.user_id, "text": text, **fields})

    async def deliver(self, key: str, text: str, fields: Document,
                      manual: int | None = None) -> str:
        ledger = self.deliveries
        if ledger is None:
            await self.send(text, **fields)
            return "SENT"
        claim = await ledger.claim(key, manual)
        if claim is None:
            return await ledger.status(key) or "PENDING"
        fence, attempts = claim
        try:
            result = await self.transport.call("sendMessage", {
                "chat_id": self.user_id, "text": text, **fields,
            })
        except RetryableSend as exc:
            step = (attempts - 1) % 5 + 1
            delay = 60.0 if step == 5 else 2 ** step * (1 + random.random() / 4)
            await ledger.finish(key, fence, "PENDING", "NOT_ACCEPTED", max(exc.delay, delay))
            return "PENDING"
        except TelegramUnavailable:
            await ledger.finish(key, fence, "UNKNOWN", "ACK_LOST")
            return "UNKNOWN"
        except TelegramConfigurationError:
            await ledger.finish(key, fence, "FAILED", "CONFIGURATION")
            raise
        message_id = result.get("message_id") if isinstance(result, dict) else None
        if type(message_id) is not int or message_id <= 0:
            await ledger.finish(key, fence, "UNKNOWN", "ACK_INVALID")
            return "UNKNOWN"
        confirmed = await ledger.finish(key, fence, "SENT", message_id=message_id)
        return "SENT" if confirmed else "UNKNOWN"

    async def notify(self, manual: int | None = None) -> None:
        ledger = self.deliveries
        if ledger:
            await ledger.recover()
        if self.presence is not None:
            for approval_id, notice in await self.presence.notices():
                if manual is not None:
                    notice = f"Consulta /pending #{manual}\n{notice}"
                if await self.deliver(f"notice:{approval_id}", notice, {}, manual) == "SENT":
                    await self.presence.mark_notice(approval_id)
        await self.queue.expire_due()
        pending = await self.queue.pending()
        self.sent.intersection_update((item.id, item.payload_hash) for item in pending)
        for item in pending:
            identity = (item.id, item.payload_hash)
            if ledger is None and identity in self.sent:
                continue
            fields: Document = {}
            try:
                payload = item.checked_payload()
            except Conflict:
                text = f"Solicitud {item.id}: integridad inválida. Sin botones."
            else:
                if ledger and not await ledger.can_notify(item.id, item.payload_hash):
                    continue
                text = (
                    f"Solicitud LAB {item.id}\nVence: {item.expires_at.isoformat()}\n"
                    f"SHA-256: {item.payload_hash}\nPayload exacto:\n{payload}"
                )
                if len(text.encode("utf-16-le")) // 2 > 4000:
                    text = f"Solicitud {item.id}: revisar localmente; payload demasiado largo."
                else:
                    fields["reply_markup"] = {"inline_keyboard": [[
                        {"text": "Aprobar", "callback_data": self.callback(item, ApprovalState.APPROVED)},
                        {"text": "Rechazar", "callback_data": self.callback(item, ApprovalState.REJECTED)},
                    ]]}
            if manual is not None:
                text = f"Consulta /pending #{manual}\n{text}"
            await self.deliver(f"request:{item.id}:{item.payload_hash}", text, fields, manual)
            if ledger is None:
                self.sent.add(identity)

    async def reply(self, update: Document, text: str) -> None:
        status = await self.deliver(f"reply:{update.get('update_id')}", text, {})
        if status in ("PENDING", "IN_FLIGHT"):
            # Reprocess this update until its durable reply is settled.
            raise TelegramUnavailable("Respuesta pendiente")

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
                if self.signing_key is None:
                    raise ValueError("Gateway sin clave de aprobación")
                actor = f"telegram:{self.user_id}"
                attempt = uuid5(NAMESPACE_URL, f"telegram:{self.user_id}:{callback_id}")
                timestamp = await self.queue.signature_timestamp(attempt)
                if timestamp is None:
                    timestamp = int(datetime.now(UTC).timestamp())
                proof = sign_approval(
                    self.signing_key, item.id, item.payload_hash, decision.value,
                    actor, attempt, timestamp,
                )
                state = await self.queue.decide(
                    item.id, item.payload_hash, decision, actor, attempt, proof,
                )
                result = f"Solicitud {state.value}. No implica ejecución."
            except (Conflict, ValueError):
                result = "Solicitud inválida, modificada o no aplicable."
            await self.transport.call(
                "answerCallbackQuery", {"callback_query_id": callback_id, "text": result}
            )
            await self.reply(update, result)
            return
        message = update.get("message")
        if not isinstance(message, dict) or not self.authorized(
            message.get("from"), message.get("chat")
        ):
            return
        command = message.get("text")
        stamp = message.get("date")
        nonce = update.get("update_id")
        confirmed = False
        if (self.presence is not None and self.presence_signer is not None
                and type(stamp) is int and 0 < stamp < 4_102_444_800
                and type(nonce) is int and 0 <= nonce <= MAX_BIGINT):
            presence_proof = self.presence_signer.sign(self.user_id, self.user_id, stamp, nonce)
            confirmed = await self.presence.note_activity(presence_proof)
        if command == "/present":
            result = ("Presencia LAB confirmada. Las solicitudes requieren revalidación."
                      if confirmed else "No se pudo confirmar la presencia LAB.")
            await self.reply(update, result)
            return
        if command in ("/status", "/digest"):
            await self.queue.expire_due()
            counts = await self.queue.digest()
            summary = "\n".join(f"{state.value}: {counts.get(state.value, 0)}"
                                for state in ApprovalState)
            if self.deliveries:
                summary += f"\nEntregas inciertas: {await self.deliveries.unknown_count()}"
            await self.reply(update, "LAB — pendientes actuales y resoluciones de hoy:\n" + summary)
        elif command == "/pending":
            self.sent.clear()
            await self.notify(update.get("update_id"))


@dataclass
class PollState:
    # Cursor de la sesión. El gateway PostgreSQL lo restaura antes del sondeo.
    offset: int = 0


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
            if gateway.deliveries:
                await gateway.deliveries.advance(update_id + 1)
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
            if isinstance(exc, RetryableSend):
                delay = max(delay, exc.delay)
            await sleep(delay)


def private_signing_key(path: Path) -> bytes:
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("No se pueden verificar permisos privados de la clave")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, encoding="ascii") as handle:
        info = os.fstat(handle.fileno())
        if info.st_uid != os.geteuid():
            raise ValueError("La clave de firma debe pertenecer al usuario efectivo")
        mode = info.st_mode
        if not stat.S_ISREG(mode) or stat.S_IMODE(mode) not in (0o400, 0o600):
            raise ValueError("La clave de firma requiere archivo regular 0400 o 0600")
        key = bytes.fromhex(handle.read().strip())
        if len(key) != 32:
            raise ValueError("La clave de firma requiere 32 bytes")
        return key


async def run() -> None:
    settings = Settings()
    user_id = int(os.environ["NUCLEO_TELEGRAM_USER_ID"])
    token = settings.secret("telegram-token")
    key = settings.secret("telegram-callback-key").encode()
    signing_path = Path(os.environ["NUCLEO_APPROVAL_SIGNING_KEY_FILE"])
    signing_key = private_signing_key(signing_path)
    kid = os.environ.get("NUCLEO_PRESENCE_KID")
    key_file = os.environ.get("NUCLEO_PRESENCE_SIGNING_KEY_FILE")
    if bool(kid) != bool(key_file):
        raise ValueError("Configuración de firma de presencia incompleta")
    signer = PresenceSigner(kid, private_signing_key(Path(key_file))) if kid and key_file else None
    pg_url = settings.pg_url("policy")
    state = PollState()

    async def session(healthy: Callable[[], None]) -> None:
        async with asyncpg.create_pool(pg_url, min_size=1, max_size=2, timeout=10) as pool:
            async with httpx.AsyncClient(timeout=40, trust_env=False) as client:
                api = TelegramAPI(client, token)
                queue = ApprovalQueue(pool)
                ledger = Deliveries(pool, user_id)
                gateway = Gateway(queue, api, user_id, key, presence=queue, deliveries=ledger,
                                  signing_key=signing_key, presence_signer=signer)
                # A single consumer owns getUpdates; the PG session releases the lock on loss.
                async with pool.acquire() as owner:
                    await owner.execute("SELECT pg_advisory_lock(80306,hashtext($1))", str(user_id))
                    state.offset = await ledger.offset()
                    while True:
                        if owner.is_closed():
                            raise ConnectionError("Sesión de sondeo interrumpida")
                        await owner.fetchval("SELECT 1")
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
