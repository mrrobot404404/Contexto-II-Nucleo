from uuid import uuid4

import pytest

from config.lab import LAB_TRANSITIONS
from core.fsm import State, StateSnapshot, transition


def test_transicion_valida() -> None:
    task = uuid4()
    snapshot = StateSnapshot(State.CREATED, 3)
    result = transition(
        task, snapshot, State.READY, "OK", "Requisitos satisfechos", allowed=LAB_TRANSITIONS
    )
    assert result is not None
    assert (result.task_id, result.current, result.target) == (task, snapshot, State.READY)


def test_transicion_invalida() -> None:
    task = uuid4()
    origin = StateSnapshot(State.CREATED, 1)
    assert transition(task, origin, State.RUNNING, "INVALID", "", allowed=LAB_TRANSITIONS) is None
    assert transition(task, origin, State.READY, "PENDIENTE_MATRIZ", "") is None


@pytest.mark.parametrize("terminal", [State.ACCEPTED, State.ABANDONED])
def test_terminal_rechazada_aun_si_hay_arista(terminal: State) -> None:
    assert (
        transition(
            uuid4(),
            StateSnapshot(terminal, 1),
            State.CREATED,
            "LATE",
            "",
            allowed={terminal: frozenset({State.CREATED})},
        )
        is None
    )
