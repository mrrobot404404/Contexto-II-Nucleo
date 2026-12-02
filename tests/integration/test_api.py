from uuid import UUID

import httpx

from core.fsm import State, StateSnapshot
from main import configure_app
from tests.conftest import Lab
from tests.fixtures import create_request


async def test_intake_y_admin_con_postgres(lab: Lab) -> None:
    app = configure_app(lab.pools["core"], lab.settings)
    intake = {"Authorization": "Bearer " + lab.settings.secret("intake")}
    admin = {"Authorization": "Bearer " + lab.settings.secret("admin")}
    body = create_request(lab.project)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        assert (await http.post("/tareas", json=body)).status_code == 401
        assert (await http.post("/tareas", json={"bad": True}, headers=intake)).status_code == 422
        bad = create_request(lab.project)
        bad["event"]["trace_id"] = "no-es-uuid"
        assert (await http.post("/tareas", json=bad, headers=intake)).status_code == 422
        created = await http.post("/tareas", json=body, headers=intake)
        assert created.status_code == 201, created.text
        task = UUID(created.json()["task_id"])
        assert await lab.store.get(task) == StateSnapshot(State.CREATED, 1)
        again = await http.post("/tareas", json=body, headers=intake)
        assert again.status_code == 201 and created.json() == again.json()

        for reservation, request, hours in (
            ("PROYECTO", create_request(lab.project), 72),
            ("PRESUPUESTO", create_request(lab.project, 5_001), 24),
        ):
            if reservation == "PROYECTO":
                request["intent"]["facts"] = {"cancela_proyecto": True}
            response = await http.post("/tareas", json=request, headers=intake)
            assert response.status_code == 202 and response.json()["reservation"] == reservation
            assert await lab.store.get(UUID(response.json()["task_id"])) is None
            approval = UUID(response.json()["id"])
            row = await lab.pools["core"].fetchrow(
                """SELECT estado, extract(epoch from expires_at-clock_timestamp())/3600 AS hours
                   FROM nucleo_lab.approval_requests WHERE approval_id=$1""",
                approval,
            )
            assert row["estado"] == "PENDING" and hours - 0.01 < float(row["hours"]) <= hours
            assert (
                await http.post("/tareas", json=request, headers=intake)
            ).json() == response.json()
            request["intent"]["irreversible"] = True
            assert (await http.post("/tareas", json=request, headers=intake)).status_code == 409

        assert (
            await http.post("/admin/kill-switch", json={"paused": True}, headers=intake)
        ).status_code == 401
        paused = await http.post("/admin/kill-switch", json={"paused": True}, headers=admin)
        assert paused.json() == {"paused": True, "blocked_tasks": 1}
        assert await lab.store.get(task) == StateSnapshot(State.BLOCKED, 2)
        assert (
            await http.post("/tareas", json=create_request(lab.project), headers=intake)
        ).status_code == 409
        status = await http.get("/admin/digest", headers=admin)
        assert status.status_code == 200 and status.json()["valid"] is True
        checkpoint = await http.post("/admin/checkpoint", headers=admin)
        assert checkpoint.status_code == 202
        assert checkpoint.json()["witnesses"] == {"git": False, "gist": False}
