import pytest
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.crypto import require_encryption_key
from app.db.models import User
from app.db.session import Base
from app.services.integrations import (
    connected_platforms,
    delete_integration,
    get_credentials,
    save_integration,
)


@pytest.fixture
def session(monkeypatch):
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as s:
        s.add_all([User(id="u1", email="a@mail.com", password_hash="x"),
                   User(id="u2", email="b@mail.com", password_hash="x")])
        s.commit()
        yield s


def test_secret_is_encrypted_at_rest_and_decrypted_on_read(session):
    save_integration(session, "u1", "wordpress", {"url": "https://site.com", "username": "me"}, "app-pass")
    stored = session.execute(text("select secret_encrypted from user_integrations")).scalar_one()
    assert "app-pass" not in stored
    creds = get_credentials(session, "u1", "wordpress")
    assert creds.secret == "app-pass" and creds.settings["url"] == "https://site.com"


def test_save_replaces_and_users_are_isolated(session):
    save_integration(session, "u1", "devto", {}, "old")
    save_integration(session, "u1", "devto", {}, "new")
    assert get_credentials(session, "u1", "devto").secret == "new"
    assert connected_platforms(session, "u1") == ["devto"]
    assert connected_platforms(session, "u2") == []
    assert get_credentials(session, "u2", "devto") is None


def test_delete(session):
    save_integration(session, "u1", "devto", {}, "k")
    assert delete_integration(session, "u1", "devto") is True
    assert delete_integration(session, "u1", "devto") is False
    assert get_credentials(session, "u1", "devto") is None


def test_changed_key_means_not_connected(session, monkeypatch):
    save_integration(session, "u1", "devto", {}, "k")
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())
    assert get_credentials(session, "u1", "devto") is None


@pytest.mark.parametrize("key", ["", "too-short"])
def test_app_refuses_to_start_without_a_valid_key(monkeypatch, key):
    monkeypatch.setattr(settings, "encryption_key", key)
    with pytest.raises(RuntimeError, match="ENCRYPTION_KEY"):
        require_encryption_key()