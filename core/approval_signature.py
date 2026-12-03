"""Etapa A LAB: autenticación del gateway, no firma personal del operador."""
from dataclasses import dataclass
from hashlib import sha256
from hmac import digest
from uuid import UUID


@dataclass(frozen=True)
class ApprovalProof:
    timestamp: int
    signature: str


def sign_approval(
    key: bytes, approval_id: UUID, payload_hash: str, decision: str,
    actor: str, attempt_id: UUID, timestamp: int,
) -> ApprovalProof:
    if len(key) != 32:
        raise ValueError("Se requieren 32 bytes de clave de aprobación")
    body = (
        f"CTX-II:P1:A:v1|{approval_id}|{payload_hash}|{decision}|"
        f"{attempt_id}|{timestamp}|{actor.encode('utf-8').hex()}"
    ).encode("ascii")
    return ApprovalProof(timestamp, digest(key, body, sha256).hex())
