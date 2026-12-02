from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NUCLEO_", extra="ignore")

    # TODO(v0.5): habilitar otro perfil con DDL, matriz y contratos aprobados.
    profile: Literal["lab"]
    pg_host: str = "127.0.0.1"
    pg_port: int = 55432
    pg_database: str = "nucleo"
    secrets_dir: Path = Path(".local-secrets")
    producer_id: str = "nucleo.lab"

    def secret(self, name: str) -> str:
        value = (self.secrets_dir / name).read_text(encoding="utf-8").strip()
        if not value:
            raise ValueError(f"Secreto vacío: {name}")
        return value

    def pg_url(self, role: str, *, sqlalchemy: bool = False) -> str:
        from urllib.parse import quote

        scheme = "postgresql+asyncpg" if sqlalchemy else "postgresql"
        password = quote(self.secret(role), safe="")
        return f"{scheme}://{role}:{password}@{self.pg_host}:{self.pg_port}/{self.pg_database}"
