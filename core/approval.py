from datetime import timedelta
from enum import StrEnum

from core.reservas import ReservaTipo


class ApprovalState(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"


TTL = {
    ReservaTipo.PRESUPUESTO: timedelta(hours=24),
    ReservaTipo.PROYECTO: timedelta(hours=72),
}
