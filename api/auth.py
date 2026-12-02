from secrets import compare_digest

from fastapi import HTTPException


def require_bearer(header: str | None, token: str) -> None:
    if header is None or not compare_digest(header.encode("utf-8"), f"Bearer {token}".encode()):
        raise HTTPException(401, "Credencial inválida", headers={"WWW-Authenticate": "Bearer"})
