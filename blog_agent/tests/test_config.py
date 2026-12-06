from app.core.config import settings


def test_psycopg_url_drops_the_sqlalchemy_driver_suffix(monkeypatch):
    monkeypatch.setattr(settings, "database_url", "postgresql+psycopg://a:b@h:5432/d")
    assert settings.psycopg_url == "postgresql://a:b@h:5432/d"