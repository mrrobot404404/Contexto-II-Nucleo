import asyncio
from typing import cast
from urllib.parse import quote

import httpx

from core.data import Document
from interfaces.ports import Effect


class BalaHTTP:
    """Adaptador configurable. La codificación del recibo es la del laboratorio."""

    def __init__(self, client: httpx.AsyncClient, execute_path: str, receipt_template: str) -> None:
        if not execute_path.startswith("/") or execute_path.startswith("//"):
            raise ValueError("Se requiere una ruta local de despacho")
        if (
            not receipt_template.startswith("/")
            or receipt_template.startswith("//")
            or receipt_template.count("{effect_key}") != 1
        ):
            raise ValueError("Se requiere una ruta local de recibo con {effect_key}")
        self.client = client
        self.execute_path = execute_path
        self.receipt_template = receipt_template

    @staticmethod
    def _decode(response: httpx.Response) -> Document | None:
        if not response.is_success:
            return None
        try:
            body = response.json()
        except ValueError:
            return None
        return cast(Document, body) if isinstance(body, dict) else None

    async def execute(self, effect: Effect) -> Document | None:
        # TODO(Bala): contrastar formato y semántica con el receptor real.
        try:
            response = await self.client.post(
                self.execute_path,
                headers={"Idempotency-Key": effect.effect_key},
                json={
                    "action_id": str(effect.action_id),
                    "effect_key": effect.effect_key,
                    "fence": effect.fence,
                    "policy_version": effect.policy_version,
                    "payload_hash": effect.payload_hash,
                    "payload": effect.payload,
                },
                follow_redirects=False,
            )
        except httpx.TransportError:
            return None
        return self._decode(response)

    async def receipt(self, effect: Effect) -> Document | None:
        path = self.receipt_template.replace("{effect_key}", quote(effect.effect_key, safe=""))
        for delay in (0.0, 0.1, 0.2):
            if delay:
                await asyncio.sleep(delay)
            try:
                response = await self.client.get(path, follow_redirects=False)
            except httpx.TransportError:
                continue
            if response.status_code not in {408, 429} and response.status_code < 500:
                return self._decode(response)
        return None
