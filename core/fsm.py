from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from uuid import UUID


class State(StrEnum):
    CREATED = "CREATED"
    READY = "READY"
    ASSIGNED = "ASSIGNED"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    RECONCILING = "RECONCILING"
    VERIFYING = "VERIFYING"
    CORRECTING = "CORRECTING"
    BLOCKED = "BLOCKED"
    ACCEPTED = "ACCEPTED"
    ABANDONED = "ABANDONED"


TERMINAL = frozenset({State.ACCEPTED, State.ABANDONED})
type TransitionTable = Mapping[State, frozenset[State]]

# TODO(v0.5): incorporar la matriz normativa cuando se reciba.
ALLOWED_TRANSITIONS: TransitionTable = MappingProxyType({})


@dataclass(frozen=True)
class StateSnapshot:
    state: State
    version: int


@dataclass(frozen=True)
class Transition:
    task_id: UUID
    current: StateSnapshot
    target: State
    reason_code: str
    reason: str


def transition(
    task_id: UUID,
    from_state: StateSnapshot,
    to_state: State,
    reason_code: str,
    reason: str,
    *,
    allowed: TransitionTable = ALLOWED_TRANSITIONS,
) -> Transition | None:
    if from_state.version < 1 or from_state.state in TERMINAL:
        return None
    if to_state not in allowed.get(from_state.state, frozenset()):
        return None
    return Transition(task_id, from_state, to_state, reason_code, reason)
