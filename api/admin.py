from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict

from adapters.checkpoints import Checkpoints
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_store import PostgresStore
from api.auth import require_bearer


class Pause(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    paused: bool


def make_router(
    store: PostgresStore,
    log: PostgresDecisionLog,
    checkpoints: Checkpoints,
    token: str,
) -> APIRouter:
    router = APIRouter(prefix="/admin")

    @router.post("/kill-switch")
    async def kill_switch(
        data: Pause,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, int | bool]:
        require_bearer(authorization, token)
        return {"paused": data.paused, "blocked_tasks": await store.kill_switch(data.paused)}

    @router.post("/checkpoint", status_code=202)
    async def checkpoint(
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        require_bearer(authorization, token)
        try:
            head = await checkpoints.request()
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        if head is None:
            raise HTTPException(409, "El log no tiene entradas")
        return {"seq": head.seq, "hash": head.hash, "witnesses": await checkpoints.status(head)}

    @router.get("/digest")
    async def digest(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
        require_bearer(authorization, token)
        head = await log.head()
        return {"seq": head.seq, "hash": head.hash, "valid": await log.verificar_cadena(head)}

    return router
