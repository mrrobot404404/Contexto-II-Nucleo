from __future__ import annotations

import hashlib
import json
from typing import Any

type Document = dict[str, Any]


def canonical(document: Document) -> str:
    return json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Conflict(ValueError):
    """Una identidad o versión ya está vinculada a otros datos."""
