from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.cors import configure_cors


def _preflight(client, origin):
    return client.options(
        "/anything", headers={"Origin": origin, "Access-Control-Request-Method": "POST"}
    )


def test_only_listed_origins_are_allowed(monkeypatch):
    monkeypatch.setattr(settings, "cors_origins", "http://localhost:5173")
    app = FastAPI()
    configure_cors(app)
    client = TestClient(app)

    ok = _preflight(client, "http://localhost:5173")
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in _preflight(client, "http://evil.example").headers