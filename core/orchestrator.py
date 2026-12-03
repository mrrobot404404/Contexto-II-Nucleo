from __future__ import annotations

import asyncio

from core.reservas import Etapa, IntentoDecision, ReservaTipo, aplica, evaluar_con_presupuesto
from interfaces.ports import ApprovalResumer, BudgetStore, DecisionLog, LLMProvider, Workflow


class Orchestrator:
    def __init__(
        self,
        workflow: Workflow,
        llm: LLMProvider,
        budgets: BudgetStore,
        log: DecisionLog,
        approvals: ApprovalResumer | None = None,
    ) -> None:
        self.workflow = workflow
        self.llm = llm
        self.budgets = budgets
        self.log = log
        self.approvals = approvals

    async def _passes(self, intent: IntentoDecision, stage: Etapa) -> bool:
        if not aplica(intent, stage):
            return True
        reservation = await evaluar_con_presupuesto(self.budgets, intent, stage)
        await self.log.registrar(
            {
                "task_id": str(intent.task_id),
                "stage": stage.value,
                "reservation": reservation.value,
            }
        )
        if reservation is ReservaTipo.NINGUNA:
            return True
        await self.workflow.request_approval(intent, reservation)
        return False

    async def run_once(self) -> bool:
        # Durable approval consumption is separate from direct action dispatch.
        if self.approvals is not None and await self.approvals.resume_next():
            return True
        work = await self.workflow.perceive()
        if work is None:
            return False
        if not await self._passes(work.intent, Etapa.PRE_LLM):
            return True
        plan = await self.workflow.interpret(work, await self.llm.generate(work.prompt))
        intents = (plan.intent, *plan.actions)
        if any(
            (item.project_id, item.task_id) != (work.intent.project_id, work.intent.task_id)
            for item in intents
        ):
            raise ValueError("El plan no corresponde a la tarea percibida")
        if not await self._passes(plan.intent, Etapa.POST_PLAN):
            return True
        for action in plan.actions:
            if not await self._passes(action, Etapa.PRE_ACCION):
                return True
            receipt = await self.workflow.act(action)
            await self.log.registrar({"task_id": str(action.task_id), "receipt": receipt})
            if receipt.get("status") == "UNKNOWN":
                return True
        return True

    async def run(self, stop: asyncio.Event, poll_seconds: float = 1.0) -> None:
        while not stop.is_set():
            if not await self.run_once():
                try:
                    await asyncio.wait_for(stop.wait(), poll_seconds)
                except TimeoutError:
                    continue
