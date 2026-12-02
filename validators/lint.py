from pathlib import Path
from subprocess import CompletedProcess

from validators.tests_runner import run_command


def lint(root: Path, timeout: float = 60) -> CompletedProcess[str]:
    return run_command(root, ("uv", "run", "--locked", "ruff", "check", "."), timeout)
