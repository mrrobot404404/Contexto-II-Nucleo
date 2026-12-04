import os
from collections.abc import Awaitable, Callable
from hmac import digest
from pathlib import Path

import pytest

from adapters import telegram_approval
from adapters.telegram_approval import private_signing_key
from core.presence_signature import PresenceSigner


def test_presence_signature_domain_and_fields() -> None:
    key = b"p" * 32
    signer = PresenceSigner("test-1", key)
    proof = signer.sign(123, 123, 1700000000, 7)
    expected = digest(key, b"CTX-II:P1:presence:v1|test-1|telegram:123|private:123|1700000000|7",
                      "sha256").hex()
    assert proof.signature == expected
    assert proof.signature not in repr(proof)
    assert repr(key) not in repr(signer)
    assert signer.sign(123, 123, 1700000000, 8).signature != expected


@pytest.mark.parametrize("kid,key", [("bad|kid", b"x" * 32), ("good", b"x")])
def test_presence_signer_rejects_invalid_config(kid: str, key: bytes) -> None:
    with pytest.raises(ValueError):
        PresenceSigner(kid, key)


@pytest.mark.skipif(os.name != "posix", reason="Permisos POSIX")
def test_private_key_disk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "key.hex"
    key = b"k" * 32
    path.write_text(key.hex(), encoding="ascii")
    for mode in (0o600, 0o400):
        path.chmod(mode)
        assert private_signing_key(path) == key
    for mode in (0o644, 0o700):
        path.chmod(mode)
        with pytest.raises(ValueError):
            private_signing_key(path)
    path.chmod(0o600)
    link = tmp_path / "link.hex"
    link.symlink_to(path)
    with pytest.raises(OSError):
        private_signing_key(link)
    with monkeypatch.context() as patch:
        patch.setattr(os, "geteuid", lambda: path.stat().st_uid + 1)
        with pytest.raises(ValueError, match="usuario efectivo"):
            private_signing_key(path)
    path.write_text("aa", encoding="ascii")
    with pytest.raises(ValueError, match="32 bytes"):
        private_signing_key(path)


@pytest.mark.skipif(os.name != "posix", reason="Permisos POSIX")
async def test_run_loads_disk_keys_without_network(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, value in (
        ("telegram-token", "synthetic-token"),
        ("telegram-callback-key", "c" * 32),
        ("postgres", "synthetic-db"),
        ("policy", "synthetic-db"),
        ("approval.hex", (b"a" * 32).hex()),
        ("presence.hex", (b"p" * 32).hex()),
    ):
        file = tmp_path / name
        file.write_text(value, encoding="ascii")
        file.chmod(0o600)
    monkeypatch.setenv("NUCLEO_PROFILE", "lab")
    monkeypatch.setenv("NUCLEO_SECRETS_DIR", str(tmp_path))
    monkeypatch.setenv("NUCLEO_TELEGRAM_USER_ID", "123")
    monkeypatch.setenv("NUCLEO_APPROVAL_SIGNING_KEY_FILE", str(tmp_path / "approval.hex"))
    monkeypatch.setenv("NUCLEO_PRESENCE_KID", "test-1")
    monkeypatch.setenv("NUCLEO_PRESENCE_SIGNING_KEY_FILE", str(tmp_path / "presence.hex"))
    called = False

    async def stop_before_network(
        session: Callable[[Callable[[], None]], Awaitable[None]],
    ) -> None:
        nonlocal called
        assert callable(session)
        called = True

    monkeypatch.setattr(telegram_approval, "supervise", stop_before_network)
    await telegram_approval.run()
    assert called
    called = False
    monkeypatch.delenv("NUCLEO_PRESENCE_SIGNING_KEY_FILE")
    with pytest.raises(ValueError, match="incompleta"):
        await telegram_approval.run()
    assert not called
