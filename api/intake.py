from typing import Annotated
from uuid import UUID

from asyncpg import UniqueViolationError
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from jsonschema import ValidationError

from api.auth import require_bearer
from core.budget import MXN
from core.data import Conflict
from core.reservas import (
    Etapa,
    HechosDecision,
    IntentoDecision,
    ReservaTipo,
    evaluar_con_presupuesto,
)
from interfaces.ports import BudgetStore, TaskStore
from validators.schema import Schema202012


def make_router(
    store: TaskStore,
    budget: BudgetStore,
    intake_schema: Schema202012,
    bus: Schema202012,
    token: str,
    producer_id: str,
) -> APIRouter:
    router = APIRouter()

    @router.post("/tareas", status_code=201, responses={202: {"description": "En aprobación"}})
    async def submit(
        request: Request,
        authorization: Annotated[str | None, Header()] = None,
    ) -> JSONResponse:
        require_bearer(authorization, token)
        try:
            body = await request.json()
            intake_schema.validate(body)
            event = body["event"]
            bus.validate(event)
            if event["event_type"] != "task.created":
                raise ValueError("Solo se admite task.created")
            if event["producer_id"] != producer_id or event["producer_role"] != "core":
                raise HTTPException(403, "Productor ajeno a la credencial de intake")
            task_id = UUID(event["task_id"])
            if (
                task_id != UUID(event["aggregate_id"])
                or event["aggregate_version"] != 1
                or event["attempt_id"] is not None
            ):
                raise ValueError("Identidad o versión inicial de tarea incompatible")
            amount = event["payload"]["cost_ceiling"]
            if amount["currency"] != MXN:
                raise ValueError("La cuenta de laboratorio opera en MXN")
            for version in (event["policy_version"], event["mandate_version"]):
                if type(version) is not int or version >= 2**31:
                    raise ValueError("Versión fuera del intervalo PostgreSQL INTEGER")
            size = event["payload"]["spec_ref"]["size_bytes"]
            if type(size) is not int or size >= 2**63:
                raise ValueError("Tamaño de artefacto fuera del intervalo PostgreSQL BIGINT")
            # El emisor autenticado de laboratorio aporta hechos ya interpretados.
            # TODO(v0.5): derivarlos de mandato, política y acción en el adaptador definitivo.
            intent = IntentoDecision(
                UUID(event["project_id"]),
                task_id,
                amount["minor_units"],
                HechosDecision(**body["intent"]["facts"]),
                body["intent"]["irreversible"],
            )
            reservation = await evaluar_con_presupuesto(budget, intent, Etapa.PRE_LLM)
            result = await store.submit(body, reservation)
        except ValidationError as error:
            location = "/".join(map(str, error.absolute_path))
            raise HTTPException(422, f"{location} {error.message}".strip()) from error
        except (Conflict, UniqueViolationError) as error:
            raise HTTPException(409, "Conflicto de identidad, mandato o política") from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return JSONResponse(
            {
                "id": str(result.id),
                "task_id": str(result.task_id),
                "reservation": result.reservation.value,
            },
            status_code=201 if result.reservation is ReservaTipo.NINGUNA else 202,
        )

    return router
