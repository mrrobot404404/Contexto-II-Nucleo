from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import cast
from uuid import UUID, uuid4

from asyncpg import Pool, Record

from core.approval import ApprovalState
from core.approval_signature import ApprovalProof
from core.data import Conflict, Document, canonical, sha256
from core.presence_signature import PresenceProof


@dataclass(frozen=True)
class Approval:
    id: UUID
    payload: Document
    payload_hash: str
    state: ApprovalState
    expires_at: datetime

    def checked_payload(self) -> str:
        text = canonical(self.payload)
        if sha256(text) != self.payload_hash:
            raise Conflict("Payload almacenado no coincide con su hash")
        return text


def _read(row: Record) -> Approval:
    return Approval(
        UUID(str(row["approval_id"])),
        cast(Document, json.loads(row["payload"])),
        str(row["payload_hash"]),
        ApprovalState(row["estado"]),
        cast(datetime, row["expires_at"]),
    )


class ApprovalQueue:
    """Usar únicamente con la identidad policy. Intake sigue a cargo de PostgresStore."""

    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def get(self, approval_id: UUID) -> Approval | None:
        row = await self.pool.fetchrow(
            "SELECT * FROM nucleo_lab.approval_requests WHERE approval_id=$1", approval_id
        )
        return None if row is None else _read(row)

    async def pending(self) -> list[Approval]:
        rows = await self.pool.fetch(
            """SELECT * FROM nucleo_lab.approval_requests
               WHERE estado='PENDING' AND expires_at>nucleo_lab.approval_clock(created_at)
               ORDER BY expires_at,approval_id"""
        )
        return [_read(row) for row in rows]

    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str,
        attempt_id: UUID | None = None, proof: ApprovalProof | None = None,
    ) -> ApprovalState:
        if decision not in (ApprovalState.APPROVED, ApprovalState.REJECTED):
            raise ValueError("Decisión humana inválida")
        if not actor or len(actor) > 128 or actor.startswith("system:"):
            raise ValueError("Actor inválido")
        return await self._resolve(approval_id, expected_hash, decision, actor, attempt_id, proof)

    async def _resolve(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str,
        attempt_id: UUID | None = None, proof: ApprovalProof | None = None,
    ) -> ApprovalState:
        item = await self.get(approval_id)
        if item is None or item.payload_hash != expected_hash:
            raise Conflict("Solicitud inexistente o hash distinto")
        attempt = attempt_id or uuid4()
        args = (approval_id, expected_hash, item.checked_payload(), decision.value, actor, attempt)
        if proof is None:
            result = await self.pool.fetchval(
                "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5,$6)", *args,
            )
        else:
            result = await self.pool.fetchval(
                "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5,$6,$7,$8)",
                *args, proof.timestamp, proof.signature,
            )
        if result not in {state.value for state in ApprovalState}:
            raise Conflict(f"Decisión no aplicada: {result}")
        return ApprovalState(result)

    async def signature_timestamp(self, attempt_id: UUID) -> int | None:
        result = await self.pool.fetchval(
            "SELECT nucleo_lab.approval_signature_timestamp($1)", attempt_id,
        )
        return None if result is None else int(result)

    async def expire_due(self) -> int:
        rows = await self.pool.fetch(
            """SELECT approval_id,payload_hash FROM nucleo_lab.approval_requests
               WHERE estado='PENDING' AND expires_at<=nucleo_lab.approval_clock(created_at)
               ORDER BY expires_at,approval_id LIMIT 100"""
        )
        count = 0
        for row in rows:
            try:
                result = await self._resolve(
                    UUID(str(row["approval_id"])),
                    str(row["payload_hash"]),
                    ApprovalState.EXPIRED,
                    "system:expiry",
                )
            except Conflict:
                continue
            count += int(result is ApprovalState.EXPIRED)
        return count

    async def digest(self) -> dict[str, int]:
        # Pendientes actuales y resoluciones del día en el huso ya utilizado por presupuesto.
        rows = await self.pool.fetch(
            """SELECT estado,count(*) AS total FROM nucleo_lab.approval_requests
               WHERE (estado='PENDING' AND expires_at>nucleo_lab.approval_clock(created_at))
                  OR (resolved_at AT TIME ZONE 'America/Mexico_City')::date =
                     (clock_timestamp() AT TIME ZONE 'America/Mexico_City')::date
               GROUP BY estado"""
        )
        return {str(row["estado"]): int(row["total"]) for row in rows}

    async def note_activity(self, proof: PresenceProof) -> bool:
        return bool(await self.pool.fetchval(
            "SELECT nucleo_lab.verify_presence($1,$2,$3,$4,$5,$6,$7)",
            proof.version, proof.kid, proof.actor_id, proof.chat_id,
            proof.timestamp, proof.nonce, proof.signature,
        ))

    async def notices(self) -> list[tuple[UUID, str]]:
        rows = await self.pool.fetch(
            """SELECT approval_id,body FROM nucleo_lab.resume_notices
               WHERE sent_at IS NULL ORDER BY approval_id"""
        )
        return [(UUID(str(row["approval_id"])), str(row["body"])) for row in rows]

    async def mark_notice(self, approval_id: UUID) -> None:
        await self.pool.execute(
            """UPDATE nucleo_lab.resume_notices SET sent_at=clock_timestamp()
               WHERE approval_id=$1 AND sent_at IS NULL""", approval_id,
        )
