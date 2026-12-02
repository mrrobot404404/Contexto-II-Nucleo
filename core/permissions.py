from dataclasses import dataclass

from core.data import Document


@dataclass(frozen=True)
class Principal:
    id: str
    role: str


@dataclass(frozen=True)
class Permissions:
    version: int
    actions: dict[str, frozenset[str]]

    def allows(self, action: str, role: str) -> bool:
        return role in self.actions.get(action, frozenset())

    def require_event(self, principal: Principal, event: Document) -> None:
        if (
            principal.id != event["producer_id"]
            or principal.role != event["producer_role"]
            or not self.allows(f"bus.{event['event_type']}", principal.role)
        ):
            raise PermissionError("El principal autenticado no puede emitir este evento")
