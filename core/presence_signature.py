"""Prueba HMAC del gateway para una actualización privada de Telegram en LAB."""
import re
from dataclasses import dataclass, field
from hmac import digest

KID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
MAX_BIGINT = 2**63 - 1


@dataclass(frozen=True)
class PresenceProof:
    version: int
    kid: str
    actor_id: int
    chat_id: int
    timestamp: int
    nonce: int
    signature: str = field(repr=False)


@dataclass(frozen=True)
class PresenceSigner:
    kid: str
    key: bytes = field(repr=False)

    def __post_init__(self) -> None:
        if not KID.fullmatch(self.kid) or len(self.key) != 32:
            raise ValueError("Identificador o clave de presencia inválidos")

    def sign(self, actor_id: int, chat_id: int, timestamp: int, nonce: int) -> PresenceProof:
        if not (0 < actor_id <= MAX_BIGINT and 0 < chat_id <= MAX_BIGINT
                and 0 < timestamp < 4_102_444_800 and 0 <= nonce <= MAX_BIGINT):
            raise ValueError("Evento de presencia fuera de rango")
        body = (f"CTX-II:P1:presence:v1|{self.kid}|telegram:{actor_id}|private:{chat_id}|"
                f"{timestamp}|{nonce}").encode("ascii")
        return PresenceProof(1, self.kid, actor_id, chat_id, timestamp, nonce,
                             digest(self.key, body, "sha256").hex())
