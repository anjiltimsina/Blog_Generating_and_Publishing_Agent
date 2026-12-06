from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("correct-horse-battery")
    assert hashed != "correct-horse-battery"
    assert verify_password("correct-horse-battery", hashed)
    assert not verify_password("wrong-password-123", hashed)


def test_token_roundtrip_and_tampering(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "x" * 48)
    token = create_access_token("user-1")
    assert decode_access_token(token) == "user-1"
    assert decode_access_token(token + "x") is None
    assert decode_access_token("not-a-token") is None


def test_expired_token_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "x" * 48)
    monkeypatch.setattr(settings, "access_token_minutes", -1)
    assert decode_access_token(create_access_token("user-1")) is None