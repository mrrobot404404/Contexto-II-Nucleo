from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from core.budget import Budget
from core.data import Document
from core.fsm import State, StateSnapshot
from core.reservas import IntentoDecision, ReservaTipo


@dataclass(frozen=True)
class Submission:
    id: UUID
    task_id: UUID
    reservation: ReservaTipo


@dataclass(frozen=True)
class Head:
    seq: int
    hash: str


@dataclass(frozen=True)
class Effect:
    action_id: UUID
    effect_key: str
    fence: int
    policy_version: int
    payload: Document
    payload_hash: str


class BalaClient(Protocol):
    async def execute(self, effect: Effect) -> Document | None: ...
    async def receipt(self, effect: Effect) -> Document | None: ...


class DecisionLog(Protocol):
    async def registrar(self, evento: Document) -> str: ...
    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool: ...
    async def head(self) -> Head: ...


class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...


class TaskStore(Protocol):
    async def submit(self, request: Document, reservation: ReservaTipo) -> Submission: ...

    async def get(self, task_id: UUID) -> StateSnapshot | None: ...

    async def transition(
        self,
        task_id: UUID,
        from_state: StateSnapshot,
        to_state: State,
        reason_code: str,
        reason: str,
    ) -> bool: ...


class BudgetStore(Protocol):
    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget: ...

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
    ) -> UUID: ...

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None: ...
    async def liberar(self, reservation_id: UUID) -> None: ...


@dataclass(frozen=True)
class Work:
    prompt: str
    intent: IntentoDecision


@dataclass(frozen=True)
class Plan:
    intent: IntentoDecision
    actions: tuple[IntentoDecision, ...]


class ApprovalResumer(Protocol):
    async def resume_next(self) -> bool: ...


class Workflow(Protocol):
    async def perceive(self) -> Work | None: ...
    async def interpret(self, work: Work, output: str) -> Plan: ...
    async def request_approval(self, intent: IntentoDecision, kind: ReservaTipo) -> None: ...
    async def act(self, intent: IntentoDecision) -> Document: ...
