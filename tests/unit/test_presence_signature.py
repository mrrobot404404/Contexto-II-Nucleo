from hmac import digest

import pytest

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
