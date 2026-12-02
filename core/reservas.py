from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from core.budget import Budget, BudgetUnavailable, money

if TYPE_CHECKING:
    from interfaces.ports import BudgetStore


class ReservaTipo(StrEnum):
    NINGUNA = "NINGUNA"
    PRESUPUESTO = "PRESUPUESTO"
    PROYECTO = "PROYECTO"


class Etapa(StrEnum):
    PRE_LLM = "PRE_LLM"
    POST_PLAN = "POST_PLAN"
    PRE_ACCION = "PRE_ACCION"


@dataclass(frozen=True)
class HechosDecision:
    flujo_recurrente: bool = False
    flujo_en_mandato: bool = False
    cambio_material_objetivo: bool = False
    cambio_material_entregable: bool = False
    obligacion_externa: bool = False
    obligacion_preautorizada: bool = False
    cambio_prioridad_interproyecto: bool = False
    cancela_proyecto: bool = False
    suprime_proyecto: bool = False
    cambia_invariantes: bool = False
    cambia_identidad: bool = False
    cambia_seguridad: bool = False


@dataclass(frozen=True)
class IntentoDecision:
    project_id: UUID
    task_id: UUID
    costo_centavos: int
    hechos: HechosDecision
    irreversible: bool = False
    presupuesto: Budget | None = None

    def __post_init__(self) -> None:
        money(self.costo_centavos)


def p1(hechos: HechosDecision) -> bool:
    return hechos.flujo_recurrente and not hechos.flujo_en_mandato


def p2(hechos: HechosDecision) -> bool:
    return hechos.cambio_material_objetivo or hechos.cambio_material_entregable


def p3(hechos: HechosDecision) -> bool:
    return hechos.obligacion_externa and not hechos.obligacion_preautorizada


def p4(hechos: HechosDecision) -> bool:
    return hechos.cambio_prioridad_interproyecto


def p5(hechos: HechosDecision) -> bool:
    return hechos.cancela_proyecto or hechos.suprime_proyecto


def p6(hechos: HechosDecision) -> bool:
    return hechos.cambia_invariantes or hechos.cambia_identidad or hechos.cambia_seguridad


PREDICADOS = (p1, p2, p3, p4, p5, p6)


def aplica(intento: IntentoDecision, etapa: Etapa) -> bool:
    match etapa:
        case Etapa.PRE_LLM:
            return True
        case Etapa.POST_PLAN:
            return intento.costo_centavos > 1_000
        case Etapa.PRE_ACCION:
            return intento.costo_centavos > 10_000 or intento.irreversible


def evaluar(intento: IntentoDecision, etapa: Etapa) -> ReservaTipo:
    if not aplica(intento, etapa):
        return ReservaTipo.NINGUNA
    if any(predicado(intento.hechos) for predicado in PREDICADOS):
        return ReservaTipo.PROYECTO
    if intento.costo_centavos and (
        intento.presupuesto is None or not intento.presupuesto.allows(intento.costo_centavos)
    ):
        return ReservaTipo.PRESUPUESTO
    return ReservaTipo.NINGUNA


async def evaluar_con_presupuesto(
    store: BudgetStore,
    intento: IntentoDecision,
    etapa: Etapa,
) -> ReservaTipo:
    if not aplica(intento, etapa):
        return ReservaTipo.NINGUNA
    try:
        budget = (
            await store.snapshot(intento.project_id, intento.task_id)
            if (intento.costo_centavos)
            else None
        )
    except BudgetUnavailable:
        budget = None
    return evaluar(replace(intento, presupuesto=budget), etapa)
