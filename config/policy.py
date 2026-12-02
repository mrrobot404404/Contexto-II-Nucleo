from pathlib import Path

import yaml

from core.permissions import Permissions


def load_permissions(path: Path) -> Permissions:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"version", "actions"}:
        raise ValueError("Se requieren version y actions en YAML")
    version, actions = data["version"], data["actions"]
    if type(version) is not int or version < 1 or not isinstance(actions, dict):
        raise ValueError("Configuración de permisos inválida")
    allowed: dict[str, frozenset[str]] = {}
    for action, roles in actions.items():
        if (
            not isinstance(action, str)
            or not action
            or not isinstance(roles, list)
            or not all(isinstance(role, str) and role for role in roles)
        ):
            raise ValueError("Cada acción debe enumerar sus roles")
        allowed[action] = frozenset(roles)
    return Permissions(version, allowed)
