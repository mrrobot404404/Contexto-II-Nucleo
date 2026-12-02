import ast
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from core.budget import Budget
from core.reservas import (
    Etapa,
    HechosDecision,
    IntentoDecision,
    ReservaTipo,
    aplica,
    evaluar,
    p1,
    p2,
    p3,
    p4,
    p5,
    p6,
)


@pytest.mark.parametrize(
    ("predicate", "reserva", "autonomo"),
    [
        (
            p1,
            HechosDecision(flujo_recurrente=True),
            HechosDecision(flujo_recurrente=True, flujo_en_mandato=True),
        ),
        (p2, HechosDecision(cambio_material_entregable=True), HechosDecision()),
        (
            p3,
            HechosDecision(obligacion_externa=True),
            HechosDecision(obligacion_externa=True, obligacion_preautorizada=True),
        ),
        (p4, HechosDecision(cambio_prioridad_interproyecto=True), HechosDecision()),
        (p5, HechosDecision(suprime_proyecto=True), HechosDecision()),
        (p6, HechosDecision(cambia_seguridad=True), HechosDecision()),
    ],
)
def test_p1_p6(
    predicate: Callable[[HechosDecision], bool],
    reserva: HechosDecision,
    autonomo: HechosDecision,
) -> None:
    assert predicate(reserva) and not predicate(autonomo)
    intent = IntentoDecision(uuid4(), uuid4(), 0, reserva)
    assert evaluar(intent, Etapa.PRE_LLM) is ReservaTipo.PROYECTO
    assert evaluar(replace(intent, hechos=autonomo), Etapa.PRE_LLM) is ReservaTipo.NINGUNA


def test_etapas_y_presupuesto() -> None:
    budget = Budget(30_000, 1_000, 2_000, 5_000, task_committed=4_000, project_exposure=2_000)
    intent = IntentoDecision(uuid4(), uuid4(), 1_000, HechosDecision(), presupuesto=budget)
    assert budget.available == 22_000
    assert evaluar(intent, Etapa.PRE_LLM) is ReservaTipo.NINGUNA
    assert not aplica(intent, Etapa.POST_PLAN)
    assert aplica(replace(intent, costo_centavos=1_001), Etapa.POST_PLAN)
    assert (
        evaluar(replace(intent, costo_centavos=1_001), Etapa.POST_PLAN) is ReservaTipo.PRESUPUESTO
    )
    assert not aplica(replace(intent, costo_centavos=10_000), Etapa.PRE_ACCION)
    assert aplica(replace(intent, costo_centavos=10_001), Etapa.PRE_ACCION)
    assert aplica(replace(intent, irreversible=True), Etapa.PRE_ACCION)
    assert evaluar(replace(intent, presupuesto=None), Etapa.PRE_LLM) is ReservaTipo.PRESUPUESTO


def test_reservas_sin_dependencia_de_adapters() -> None:
    tree = ast.parse(Path("core/reservas.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all("adapters" not in alias.name.split(".") for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert "adapters" not in (node.module or "").split(".")
            assert all(alias.name != "llm_router" for alias in node.names)
        if isinstance(node, ast.Call):
            assert not (isinstance(node.func, ast.Name) and node.func.id == "__import__")
            assert not (isinstance(node.func, ast.Attribute) and node.func.attr == "import_module")
