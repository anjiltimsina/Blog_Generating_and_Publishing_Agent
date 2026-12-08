"""Encrypts user secrets (publishing passwords and API keys) before they reach the database."""
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _fernet() -> Fernet:
    return Fernet(settings.encryption_key.encode())


def encrypt(plain: str) -> str:
    return _fernet().encrypt(plain.encode()).decode()


def decrypt(token: str) -> str | None:
    """None if the value can't be decrypted (for example, the key was changed)."""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        return None


def require_encryption_key() -> None:
    try:
        Fernet(settings.encryption_key.encode())
    except (ValueError, TypeError):
        raise RuntimeError(
            "ENCRYPTION_KEY is missing or invalid. Generate one with: "
            'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
        ) from None