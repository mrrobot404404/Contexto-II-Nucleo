from collections.abc import Sequence
from pathlib import Path
from subprocess import CompletedProcess, run


def run_command(root: Path, arguments: Sequence[str], timeout: float) -> CompletedProcess[str]:
    return run(arguments, cwd=root, timeout=timeout, text=True, capture_output=True, check=False)


def run_tests(root: Path, timeout: float = 120) -> CompletedProcess[str]:
    return run_command(root, ("uv", "run", "--locked", "pytest", "tests/unit"), timeout)
