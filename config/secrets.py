import os
import secrets
from pathlib import Path

ROLES = ("core", "policy", "executor", "verifier", "audit")
FILES = ("postgres", *ROLES, "intake", "admin")


def generate(directory: Path) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name in FILES:
        try:
            descriptor = os.open(directory / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(secrets.token_urlsafe(32) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, nargs="?", default=Path(".local-secrets"))
    generate(parser.parse_args().directory)
