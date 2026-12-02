from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from interfaces.ports import LLMProvider


@dataclass(frozen=True)
class OllamaProvider:
    client: httpx.AsyncClient
    model: str

    async def generate(self, prompt: str) -> str:
        response = await self.client.post(
            "/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False},
        )
        response.raise_for_status()
        text = response.json().get("response")
        if not isinstance(text, str):
            raise ValueError("Respuesta Ollama inválida")
        return text


class LLMRouter:
    def __init__(
        self,
        tiers: tuple[LLMProvider, LLMProvider, LLMProvider],
        acceptable: Callable[[str], bool],
        *,
        speculate_after: float | None = None,
    ) -> None:
        if speculate_after is not None and speculate_after <= 0:
            raise ValueError("La demora de escalamiento debe ser positiva")
        self.tiers = tiers
        self.acceptable = acceptable
        # Configurar solo si el mandato autoriza consumir dos tiers a la vez.
        self.speculate_after = speculate_after

    async def generate(self, prompt: str) -> str:
        active = {asyncio.create_task(self.tiers[0].generate(prompt)): 0}
        next_tier = 1
        try:
            while active:
                timeout = self.speculate_after if next_tier < len(self.tiers) else None
                done, _ = await asyncio.wait(
                    active,
                    timeout=timeout,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in sorted(done, key=active.__getitem__):
                    del active[task]
                    try:
                        output = task.result()
                    except (httpx.HTTPError, ValueError, TimeoutError):
                        continue
                    if self.acceptable(output):
                        return output
                if (not done or not active) and next_tier < len(self.tiers):
                    task = asyncio.create_task(self.tiers[next_tier].generate(prompt))
                    active[task] = next_tier
                    next_tier += 1
        finally:
            for task in active:
                task.cancel()
            await asyncio.gather(*active, return_exceptions=True)
        raise ValueError("Ningún tier produjo una respuesta admisible")
