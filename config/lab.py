from types import MappingProxyType

from core.fsm import State, TransitionTable

# Estas aristas permiten ejecutar los casos de laboratorio. La matriz v0.5
# completa debe sustituir esta configuración antes de habilitar producción.
LAB_TRANSITIONS: TransitionTable = MappingProxyType(
    {
        State.CREATED: frozenset({State.READY}),
        State.READY: frozenset({State.ASSIGNED}),
        State.ASSIGNED: frozenset({State.RUNNING}),
        State.RUNNING: frozenset({State.RECONCILING, State.VERIFYING, State.WAITING_APPROVAL}),
        State.WAITING_APPROVAL: frozenset({State.READY, State.CORRECTING, State.BLOCKED}),
        State.RECONCILING: frozenset({State.BLOCKED}),
        State.VERIFYING: frozenset({State.ACCEPTED}),
    }
)
