"""Per-user publishing connections. Secrets are encrypted at rest and only
decrypted at the moment of publishing; they never enter the graph state."""
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt, encrypt
from app.db.models import UserIntegration


@dataclass
class Credentials:
    platform: str
    settings: dict  # non-secret, e.g. {"url": ..., "username": ...}
    secret: str     # app password or API key, decrypted


def save_integration(session: Session, user_id: str, platform: str, settings: dict, secret: str) -> None:
    """Create or replace the user's connection for one platform."""
    row = session.scalar(
        select(UserIntegration).where(
            UserIntegration.user_id == user_id, UserIntegration.platform == platform
        )
    )
    if row is None:
        row = UserIntegration(user_id=user_id, platform=platform)
        session.add(row)
    row.settings = settings
    row.secret_encrypted = encrypt(secret)
    session.commit()


def list_integrations(session: Session, user_id: str) -> list[UserIntegration]:
    return list(
        session.scalars(
            select(UserIntegration)
            .where(UserIntegration.user_id == user_id, UserIntegration.platform.not_in(("ai", "ai_image")))
            .order_by(UserIntegration.platform)
        )
    )


def connected_platforms(session: Session, user_id: str) -> list[str]:
    return [row.platform for row in list_integrations(session, user_id)]


def get_credentials(session: Session, user_id: str, platform: str) -> Credentials | None:
    row = session.scalar(
        select(UserIntegration).where(
            UserIntegration.user_id == user_id, UserIntegration.platform == platform
        )
    )
    if row is None:
        return None
    secret = decrypt(row.secret_encrypted)
    if secret is None:
        return None
    return Credentials(platform, dict(row.settings or {}), secret)


def delete_integration(session: Session, user_id: str, platform: str) -> bool:
    result = session.execute(
        delete(UserIntegration).where(
            UserIntegration.user_id == user_id, UserIntegration.platform == platform
        )
    )
    session.commit()
    return result.rowcount == 1