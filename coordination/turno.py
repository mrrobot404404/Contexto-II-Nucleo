"""Turno único de Contexto II. Ejecutar solo por el publicador autorizado."""
from __future__ import annotations

import argparse
import json
import subprocess
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

REF = "refs/heads/coord/turno"


def git(*args: str, data: str | None = None) -> str:
    return subprocess.run(
        ["git", *args], input=data, text=True, capture_output=True, check=True
    ).stdout.strip()


def read(remote: str) -> tuple[str, dict[str, Any]]:
    local = "refs/ctx-turno/" + uuid.uuid4().hex
    try:
        git("fetch", "--no-tags", remote, f"{REF}:{local}")
        parent = git("rev-parse", local)
        state = json.loads(git("show", f"{parent}:TURNO.json"))
        if not isinstance(state, dict) or state.get("version") != 1:
            raise ValueError("Registro inválido; detener y revisar")
        return parent, state
    finally:
        git("update-ref", "-d", local)


def publish(remote: str, parent: str, state: dict[str, Any]) -> str:
    blob = git("hash-object", "-w", "--stdin", data=json.dumps(state, ensure_ascii=True, indent=2) + "\n")
    tree = git("mktree", data=f"100644 blob {blob}\tTURNO.json\n")
    commit = git("commit-tree", tree, "-p", parent, "-m", "coord: turno [skip ci]")
    # Dos sucesores de un mismo padre son divergentes. Nunca forzar el push.
    git("push", remote, f"{commit}:{REF}")
    return commit


def effective(state: dict[str, Any], now: datetime) -> str:
    status = str(state["status"])
    if status == "OCUPADO":
        until = state.get("expires_at")
        if not until or datetime.fromisoformat(until) <= now:
            return "POR CONFIRMAR"
    if status not in {"LIBRE", "OCUPADO", "POR CONFIRMAR"}:
        raise ValueError("Estado inválido; detener y revisar")
    return status


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["status", "acquire", "heartbeat", "release", "recover"])
    p.add_argument("--remote", default="origin")
    p.add_argument("--agent")
    p.add_argument("--session")
    p.add_argument("--task")
    p.add_argument("--scope")
    p.add_argument("--branch")
    p.add_argument("--base")
    p.add_argument("--turn-id")
    p.add_argument("--evidence")
    p.add_argument("--minutes", type=int, default=60)
    a = p.parse_args()
    parent, state = read(a.remote)
    now = datetime.now(timezone.utc)
    status = effective(state, now)
    if a.command == "status":
        print(json.dumps({**state, "effective_status": status, "state_commit": parent}, indent=2, ensure_ascii=False))
        return
    if not 1 <= a.minutes <= 240:
        p.error("Duración permitida: 1 a 240 minutos")
    if a.command == "acquire":
        if status != "LIBRE":
            p.error(f"Turno no disponible: {status}")
        if not all((a.agent, a.session, a.task, a.scope, a.branch, a.base)) or a.branch in {"main", "coord/turno"}:
            p.error("Indica agente, sesión, tarea, alcance, rama de trabajo y commit base")
        if a.base is None or len(a.base) != 40 or any(c not in "0123456789abcdef" for c in a.base):
            p.error("Commit base SHA-1 completo requerido")
        git("check-ref-format", "--branch", a.branch)
        state = {"version": 1, "status": "OCUPADO", "turn_id": uuid.uuid4().hex,
                 "agent": a.agent, "session": a.session, "task": a.task, "scope": a.scope,
                 "work_branch": a.branch, "base": a.base, "evidence": a.evidence}
    else:
        if not a.turn_id or a.turn_id != state.get("turn_id") or not a.session or a.session != state.get("session"):
            p.error("Identidad del turno o sesión incorrecta")
        if a.command == "recover":
            if status != "POR CONFIRMAR" or not a.evidence:
                p.error("Recuperación requiere turno vencido y evidencia de conciliación")
        elif status != "OCUPADO":
            p.error("Turno no activo; requiere conciliación por el publicador")
        if a.command in {"release", "recover"}:
            if not a.evidence:
                p.error("Cierre requiere evidencia: commit/PR/CI o constancia de no cambios y entrega")
            state["status"] = "LIBRE"
            state["evidence"] = a.evidence
        elif a.evidence:
            state["evidence"] = a.evidence
    state["updated_at"] = now.isoformat()
    state["expires_at"] = (now + timedelta(minutes=a.minutes)).isoformat() if state["status"] == "OCUPADO" else None
    commit = publish(a.remote, parent, state)
    print(json.dumps({**state, "state_commit": commit}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (subprocess.CalledProcessError, ValueError, KeyError) as exc:
        raise SystemExit(f"Turno no confirmado; revisar estado remoto antes de continuar: {exc}") from exc
