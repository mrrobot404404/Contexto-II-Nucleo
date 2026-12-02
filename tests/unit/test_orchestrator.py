from dataclasses import replace
from uuid import UUID, uuid4

from core.budget import Budget
from core.data import Document
from core.orchestrator import Orchestrator
from core.reservas import HechosDecision, IntentoDecision, ReservaTipo
from interfaces.ports import Head, Plan, Work


class Doubles:
    def __init__(self, work: Work, plan: Plan) -> None:
        self.work, self.plan = work, plan
        self.steps: list[str] = []
        self.logged: list[Document] = []

    async def perceive(self) -> Work:
        return self.work

    async def generate(self, prompt: str) -> str:
        self.steps.append("llm")
        return prompt

    async def interpret(self, work: Work, output: str) -> Plan:
        return self.plan

    async def request_approval(self, intent: IntentoDecision, kind: ReservaTipo) -> None:
        self.steps.append(f"approval:{kind}")

    async def act(self, intent: IntentoDecision) -> Document:
        self.steps.append("act")
        return {"status": "CONFIRMED"}

    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget:
        return Budget(30_000, 0, 0, 0)

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
    ) -> UUID:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def liberar(self, reservation_id: UUID) -> None:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def registrar(self, evento: Document) -> str:
        self.logged.append(evento)
        return "0" * 64

    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool:
        return True

    async def head(self) -> Head:
        return Head(len(self.logged), "0" * 64)


async def test_c1_c2_c3_en_el_bucle() -> None:
    base = IntentoDecision(uuid4(), uuid4(), 0, HechosDecision())
    high = replace(base, costo_centavos=2_000)
    irreversible = replace(base, irreversible=True)
    doubles = Doubles(Work("p", base), Plan(high, (irreversible,)))
    assert await Orchestrator(doubles, doubles, doubles, doubles).run_once()
    assert doubles.steps == ["llm", "act"]
    assert [item["stage"] for item in doubles.logged[:3]] == ["PRE_LLM", "POST_PLAN", "PRE_ACCION"]

    needs_approval = replace(base, hechos=HechosDecision(cancela_proyecto=True))
    for work, plan, stages in (
        (Work("p", needs_approval), Plan(base, ()), ["approval:PROYECTO"]),
        (
            Work("p", base),
            Plan(replace(needs_approval, costo_centavos=1_001), ()),
            ["llm", "approval:PROYECTO"],
        ),
        (
            Work("p", base),
            Plan(base, (replace(needs_approval, irreversible=True),)),
            ["llm", "approval:PROYECTO"],
        ),
    ):
        doubles = Doubles(work, plan)
        assert await Orchestrator(doubles, doubles, doubles, doubles).run_once()
        assert doubles.steps == stages
