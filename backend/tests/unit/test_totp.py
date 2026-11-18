"""TOTP (RFC 6238) y cifrado del secreto en reposo."""

import base64
from urllib.parse import parse_qs, urlparse

import pytest

from ecovision.modules.identity.domain.totp import (
    STEP_S,
    code_at,
    manual_key,
    matching_step,
    provisioning_uri,
)
from ecovision.modules.identity.infrastructure.aes_cipher import AesGcmCipher

RFC_SECRET = b"12345678901234567890"  # RFC 6238, apéndice B (SHA-1)


@pytest.mark.parametrize(
    ("unix_time", "expected"),
    [
        (59, "94287082"),
        (1111111109, "07081804"),
        (1234567890, "89005924"),
        (2000000000, "69279037"),
    ],
)
def test_rfc6238_vectors(unix_time: int, expected: str) -> None:
    assert code_at(RFC_SECRET, unix_time // STEP_S, digits=8) == expected


def test_drift_replay_and_malformed_codes() -> None:
    now = 1_800_000_000
    step = now // STEP_S
    assert matching_step(RFC_SECRET, code_at(RFC_SECRET, step), now, None) == step
    assert matching_step(RFC_SECRET, code_at(RFC_SECRET, step - 1), now, None) == step - 1  # ±30 s
    assert matching_step(RFC_SECRET, code_at(RFC_SECRET, step + 2), now, None) is None
    # Un código ya usado (o uno anterior) no vuelve a servir.
    assert matching_step(RFC_SECRET, code_at(RFC_SECRET, step), now, last_step=step) is None
    assert matching_step(RFC_SECRET, code_at(RFC_SECRET, step - 1), now, last_step=step) is None
    spaced = code_at(RFC_SECRET, step)
    assert matching_step(RFC_SECRET, f"{spaced[:3]} {spaced[3:]}", now, None) == step
    for bad in ("", "12345", "1234567", "abcdef"):
        assert matching_step(RFC_SECRET, bad, now, None) is None


def test_provisioning_uri_and_manual_key_carry_the_same_secret() -> None:
    uri = urlparse(provisioning_uri(RFC_SECRET, "admin@example.org"))
    query = parse_qs(uri.query)
    assert uri.scheme == "otpauth" and uri.netloc == "totp"
    assert query["issuer"] == ["EcoVision Medellín"] and query["digits"] == ["6"]
    key = manual_key(RFC_SECRET).replace(" ", "")
    assert query["secret"] == [key]
    assert base64.b32decode(key + "=" * (-len(key) % 8)) == RFC_SECRET


def test_cipher_round_trip_bound_to_the_account() -> None:
    cipher = AesGcmCipher("una-clave-larga-y-aleatoria-de-prueba")
    blob = cipher.encrypt(RFC_SECRET, b"user-a")
    assert RFC_SECRET not in blob and blob[:1] == b"\x01"
    assert cipher.decrypt(blob, b"user-a") == RFC_SECRET
    with pytest.raises(ValueError):  # copiado a otra cuenta
        cipher.decrypt(blob, b"user-b")
    with pytest.raises(ValueError):  # alterado
        cipher.decrypt(blob[:-1] + bytes([blob[-1] ^ 1]), b"user-a")
    with pytest.raises(ValueError):  # otra clave
        AesGcmCipher("otra-clave-distinta-de-prueba").decrypt(blob, b"user-a")
    with pytest.raises(ValueError):
        AesGcmCipher("corta")
