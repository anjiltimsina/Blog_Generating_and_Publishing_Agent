import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, Text, UniqueConstraint

from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Run(Base):
    """One blog-generation run. Its id is also the LangGraph thread id."""

    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    topic: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="running")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    publications: Mapped[list | None] = mapped_column(JSON, nullable=True)
    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), index=True, nullable=True
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    # set once the user has left the welcome samples page; shown only on the first sign-in
    seen_samples_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

class UserIntegration(Base):
    """A user's connection to one publishing platform. The secret is Fernet-encrypted."""

    __tablename__ = "user_integrations"
    __table_args__ = (
        UniqueConstraint("user_id", "platform", name="uq_user_integrations_user_platform"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", name="fk_user_integrations_user_id_users", ondelete="CASCADE"),
        index=True,
    )
    platform: Mapped[str] = mapped_column(String(32))
    settings: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    secret_encrypted: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    
class RunEvent(Base):
    """One step of a run's progress (a search, a score...), shown live in the frontend.
    Append-only, so parallel research workers never overwrite each other."""

    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("runs.id", name="fk_run_events_run_id_runs", ondelete="CASCADE"), index=True
    )
    sub_topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    kind: Mapped[str] = mapped_column(String(32))
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

class RunImage(Base):
    """A picture drawn for a blog. Served publicly at /images/<id>.png so published posts
    can show it; the id is random and unguessable. Deleted with its blog."""

    __tablename__ = "run_images"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    run_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("runs.id", name="fk_run_images_run_id_runs", ondelete="CASCADE"), index=True, nullable=True
    )
    mime: Mapped[str] = mapped_column(String(32), default="image/png")
    data: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)