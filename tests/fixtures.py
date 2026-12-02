from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

from core.data import Document
from core.fsm import State


def create_request(project_id: UUID, cents: int = 0) -> Document:
    now = datetime.now(UTC)
    task_id = str(uuid4())
    return {
        "event": {
            "schema_version": "1.0.0",
            "event_id": str(uuid4()),
            "event_type": "task.created",
            "occurred_at": now.isoformat(),
            "producer_id": "nucleo.lab",
            "producer_role": "core",
            "project_id": str(project_id),
            "mandate_version": 1,
            "policy_version": 1,
            "correlation_id": str(uuid4()),
            "causation_id": None,
            "trace_id": str(uuid4()),
            "task_id": task_id,
            "attempt_id": None,
            "aggregate_type": "task",
            "aggregate_id": task_id,
            "aggregate_version": 1,
            "payload": {
                "objective_id": str(uuid4()),
                "spec_ref": {
                    "artifact_id": str(uuid4()),
                    "sha256": "a" * 64,
                    "media_type": "text/plain",
                    "size_bytes": 1,
                },
                "deadline": (now + timedelta(days=1)).isoformat(),
                "max_attempts": 1,
                "cost_ceiling": {"currency": "MXN", "minor_units": cents},
                "dependency_ids": [],
            },
        },
        "intent": {"irreversible": False, "facts": {}},
    }


def state_event(request: Document, from_state: State, to_state: State, version: int) -> Document:
    event = deepcopy(cast(Document, request["event"]))
    event.update(
        event_id=str(uuid4()),
        event_type="task.state_changed",
        aggregate_version=version,
        payload={
            "from_state": from_state.value,
            "to_state": to_state.value,
            "reason_code": "LAB",
            "reason": "Movimiento de laboratorio",
        },
    )
    return event
