import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from core.data import Document


class Schema202012:
    def __init__(self, path: Path) -> None:
        schema = json.loads(path.read_text(encoding="utf-8"))
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            raise ValueError(f"Se requiere JSON Schema Draft 2020-12: {path}")
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def validate(self, document: Document) -> None:
        self.validator.validate(document)
