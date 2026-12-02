from collections.abc import Callable, Mapping

from core.data import Document


def evaluate(
    criteria: Mapping[str, Callable[[Document], bool]], evidence: Document
) -> dict[str, bool]:
    return {name: test(evidence) is True for name, test in criteria.items()}
