import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import ai as ai_api
from app.api import auth as auth_api
from app.api import images as images_api
from app.api import integrations as integrations_api
from app.api import runs as runs_api
from app.api.runtime import runtime
from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db.models import Run, User
from app.db.session import Base, get_session
from app.llm.context import AIConfig
from app.services.ai_settings import save_ai_config

PASSWORD = "correct-horse-1"


class _Interrupt:
    def __init__(self, value):
        self.value = value


class _Task:
    def __init__(self, value):
        self.interrupts = (_Interrupt(value),)


class _Snapshot:
    def __init__(self, pause, next_nodes, values=None):
        self.values = values or {}
        self.tasks = (_Task(pause),) if pause else ()
        self.next = next_nodes


class FakeGraph:
    def __init__(self, pause=None, next_nodes=("x",), values=None):
        self.pause, self.next_nodes, self.values = pause, next_nodes, values

    def get_state(self, config):
        return _Snapshot(self.pause, self.next_nodes, self.values)

class Api:
    def __init__(self, app, Session, started):
        self.app, self.Session, self.started = app, Session, started

    def make_user(self, email="alice@mail.com", ai=True) -> str:
        """A user who has already saved their own AI key, unless ai=False."""
        with self.Session() as session:
            user = User(email=email, password_hash=hash_password(PASSWORD))
            session.add(user)
            session.commit()
            if ai:
                save_ai_config(session, user.id, AIConfig("cerebras", "gpt-oss-120b", "csk-test-key-1234"))
            return user.id

    def client_for(self, user_id: str) -> TestClient:
        token = create_access_token(user_id)
        return TestClient(self.app, headers={"Authorization": f"Bearer {token}"})

    def make_run(self, user_id: str, status: str) -> str:
        with self.Session() as session:
            run = Run(topic="t", status=status, user_id=user_id)
            session.add(run)
            session.commit()
            return run.id


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", "x" * 48)
    monkeypatch.setattr(settings, "encryption_key", Fernet.generate_key().decode())
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(auth_api.router)
    app.include_router(runs_api.router)
    app.include_router(integrations_api.router)
    app.include_router(ai_api.router)
    app.include_router(images_api.router)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_session] = override

    saved = (runtime.graph, runtime.session_factory)
    runtime.graph, runtime.session_factory = FakeGraph(), Session
    started = []
    monkeypatch.setattr(runs_api, "execute", lambda run_id, graph_input: started.append((run_id, graph_input)))
    yield Api(app, Session, started)
    runtime.graph, runtime.session_factory = saved


# ---------- login ----------

def test_register_login_and_me(api):
    c = TestClient(api.app)
    assert c.post("/auth/register", json={"email": "Bob@Mail.com", "password": PASSWORD}).status_code == 201
    login = c.post("/auth/login", data={"username": "bob@mail.com", "password": PASSWORD})
    assert login.status_code == 200
    me = c.get("/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert me.json()["email"] == "bob@mail.com"


def test_duplicate_email_wrong_password_and_short_password(api):
    c = TestClient(api.app)
    body = {"email": "bob@mail.com", "password": PASSWORD}
    assert c.post("/auth/register", json=body).status_code == 201
    assert c.post("/auth/register", json=body).status_code == 409
    assert c.post("/auth/register", json={"email": "x@mail.com", "password": "short"}).status_code == 422
    assert c.post("/auth/login", data={"username": "bob@mail.com", "password": "wrong-password-1"}).status_code == 401
    assert c.post("/auth/login", data={"username": "nobody@mail.com", "password": PASSWORD}).status_code == 401


def test_registration_can_be_closed(api, monkeypatch):
    monkeypatch.setattr(settings, "allow_registration", False)
    c = TestClient(api.app)
    assert c.post("/auth/register", json={"email": "bob@mail.com", "password": PASSWORD}).status_code == 403


# ---------- ownership and limits ----------

def test_runs_require_a_token(api):
    assert TestClient(api.app).get("/runs").status_code == 401
    assert TestClient(api.app).post("/runs", data={"topic": "Solar in Nepal"}).status_code == 401


def test_someone_elses_run_looks_like_it_does_not_exist(api):
    alice, bob = api.make_user("alice@mail.com"), api.make_user("bob@mail.com")
    run_id = api.make_run(alice, "completed")
    assert api.client_for(alice).get(f"/runs/{run_id}").status_code == 200
    assert api.client_for(bob).get(f"/runs/{run_id}").status_code == 404
    assert api.client_for(bob).get("/runs").json() == []


def test_daily_run_limit(api, monkeypatch):
    monkeypatch.setattr(settings, "max_runs_per_day", 1)
    c = api.client_for(api.make_user())
    assert c.post("/runs", data={"topic": "Solar in Nepal"}).status_code == 202
    assert c.post("/runs", data={"topic": "Wind in Nepal"}).status_code == 429


# ---------- the run endpoints (as the owner) ----------

def test_unknown_run_is_404(api):
    assert api.client_for(api.make_user()).get("/runs/nope").status_code == 404


def test_start_run_returns_202_and_schedules_the_graph(api):
    c = api.client_for(api.make_user())
    r = c.post("/runs", data={"topic": "Solar in Nepal", "num_sections": "3"})
    assert r.status_code == 202
    assert api.started[0][0] == r.json()["run_id"]
    assert api.started[0][1]["num_sections"] == 3
    assert api.started[0][1]["user_id"]  # publishing uses the run owner's accounts


def test_start_run_rejects_a_fake_pdf_and_bad_input(api):
    c = api.client_for(api.make_user())
    fake = c.post(
        "/runs",
        data={"topic": "Solar in Nepal"},
        files={"pdfs": ("x.pdf", b"not a pdf", "application/pdf")},
    )
    assert fake.status_code == 422
    assert c.post("/runs", data={"topic": "ab"}).status_code == 422
    assert c.post("/runs", data={"topic": "Solar in Nepal", "num_sections": "99"}).status_code == 422
    assert not api.started


def test_resume_is_refused_while_the_run_is_working(api):
    user = api.make_user()
    run_id = api.make_run(user, "running")
    r = api.client_for(user).post(f"/runs/{run_id}/resume", json={"approved": True})
    assert r.status_code == 409


def test_resume_validates_the_answer_and_blocks_double_resume(api):
    runtime.graph = FakeGraph(pause={"type": "review_blog"})
    user = api.make_user()
    c = api.client_for(user)
    run_id = api.make_run(user, "waiting_for_approval")

    assert c.post(f"/runs/{run_id}/resume", json={"action": "dance"}).status_code == 422
    assert not api.started

    assert c.post(f"/runs/{run_id}/resume", json={"action": "approve"}).status_code == 202
    assert len(api.started) == 1
    assert c.post(f"/runs/{run_id}/resume", json={"action": "approve"}).status_code == 409


def test_only_failed_runs_can_be_retried(api):
    user = api.make_user()
    run_id = api.make_run(user, "completed")
    assert api.client_for(user).post(f"/runs/{run_id}/retry").status_code == 409

def test_login_is_rate_limited(api):
    c = TestClient(api.app)
    bad = {"username": "x@mail.com", "password": "wrong-password-1"}
    codes = [c.post("/auth/login", data=bad).status_code for _ in range(12)]
    assert codes[:10] == [401] * 10
    assert codes[10] == 429


def test_download_is_built_from_the_saved_draft(api):
    runtime.graph = FakeGraph(
        values={"draft_markdown": "# My Blog\n\nHi", "draft_html": "<h1>My Blog</h1>", "publish_description": "d"}
    )
    user = api.make_user()
    run_id = api.make_run(user, "completed")
    c = api.client_for(user)

    md = c.get(f"/runs/{run_id}/files/md")
    assert md.status_code == 200 and md.text.startswith("# My Blog")
    assert "my-blog.md" in md.headers["content-disposition"]
    assert "<title>My Blog</title>" in c.get(f"/runs/{run_id}/files/html").text


# ---------- per-user publishing accounts ----------

@pytest.fixture
def devto_verify(monkeypatch):
    """dev.to accepts only the key 'good-key'."""
    from app.services.publishers import PUBLISHERS, PublisherError

    def verify(creds):
        if creds.secret != "good-key":
            raise PublisherError("dev.to rejected this API key.")
        return "anjil"

    monkeypatch.setattr(PUBLISHERS["devto"], "verify", verify)


def test_connect_list_and_disconnect_devto(api, devto_verify):
    alice, bob = api.make_user(), api.make_user("bob@mail.com")
    c = api.client_for(alice)

    assert c.put("/me/integrations/devto", json={"api_key": "bad-key"}).status_code == 422
    r = c.put("/me/integrations/devto", json={"api_key": "good-key"})
    assert r.status_code == 200 and r.json()["account"] == "anjil"

    listed = c.get("/me/integrations")
    assert [i["platform"] for i in listed.json()] == ["devto"]
    assert "good-key" not in listed.text  # secrets are never returned
    assert api.client_for(bob).get("/me/integrations").json() == []

    assert c.delete("/me/integrations/devto").status_code == 204
    assert c.delete("/me/integrations/devto").status_code == 404
    assert c.get("/me/integrations").json() == []


def test_wordpress_rejects_non_https_urls(api):
    c = api.client_for(api.make_user())
    r = c.put(
        "/me/integrations/wordpress",
        json={"url": "http://myblog.com", "username": "me", "app_password": "x"},
    )
    assert r.status_code == 422 and "https" in r.text


def test_can_only_publish_to_your_own_connected_platforms(api, devto_verify):
    runtime.graph = FakeGraph(pause={"type": "choose_output"})
    user = api.make_user()
    c = api.client_for(user)
    run_id = api.make_run(user, "waiting_for_approval")

    assert c.post(f"/runs/{run_id}/resume", json={"platforms": ["devto"]}).status_code == 422
    c.put("/me/integrations/devto", json={"api_key": "good-key"})
    r = c.post(f"/runs/{run_id}/resume", json={"platforms": ["devto"], "publish_as_draft": False})
    assert r.status_code == 202
    assert api.started[-1][1].resume == {"platforms": ["devto"], "publish_as_draft": False}

# ---------- Google sign-in and the welcome samples ----------

@pytest.fixture
def google(monkeypatch):
    """Google accepts the credential 'good:<email>' and rejects anything else."""
    from app.api import auth as auth_module
    from app.services.google_auth import GoogleAuthError

    def verify(credential):
        if not credential.startswith("good:"):
            raise GoogleAuthError("Google sign-in could not be verified. Please try again.")
        return credential.removeprefix("good:").lower()

    monkeypatch.setattr(auth_module, "verify_google_token", verify)
    return lambda email: {"credential": "good:" + email + "-padding-to-20-chars"}


def test_google_creates_the_account_once_then_signs_in(api, google):
    c = TestClient(api.app)
    first = c.post("/auth/google", json=google("New@Gmail.com"))
    assert first.status_code == 200
    token = first.json()["access_token"]
    me = c.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["email"].startswith("new@gmail.com") and me["seen_samples"] is False

    again = c.post("/auth/google", json=google("new@gmail.com"))
    assert again.status_code == 200
    again_me = c.get("/auth/me", headers={"Authorization": f"Bearer {again.json()['access_token']}"}).json()
    assert again_me["id"] == me["id"]  # same account, not a second one


def test_google_rejects_bad_credentials_and_closed_signup(api, google, monkeypatch):
    c = TestClient(api.app)
    assert c.post("/auth/google", json={"credential": "x" * 30}).status_code == 401
    monkeypatch.setattr(settings, "allow_google_signup", False)
    assert c.post("/auth/google", json=google("stranger@gmail.com")).status_code == 403


def test_google_password_cannot_be_used_to_log_in(api, google):
    c = TestClient(api.app)
    c.post("/auth/google", json=google("g@gmail.com"))
    r = c.post("/auth/login", data={"username": "g@gmail.com-padding-to-20-chars", "password": "a-guess-at-it"})
    assert r.status_code == 401


def test_samples_are_marked_seen_once(api):
    user = api.make_user()
    c = api.client_for(user)
    assert c.get("/auth/me").json()["seen_samples"] is False
    assert c.post("/auth/me/seen-samples").status_code == 204
    assert c.post("/auth/me/seen-samples").status_code == 204
    assert c.get("/auth/me").json()["seen_samples"] is True


def test_auth_config_shows_the_google_client_id(api, monkeypatch):
    c = TestClient(api.app)
    monkeypatch.setattr(settings, "google_client_id", "")
    assert c.get("/auth/config").json() == {"google_client_id": None}
    monkeypatch.setattr(settings, "google_client_id", "123.apps.googleusercontent.com")
    assert c.get("/auth/config").json() == {"google_client_id": "123.apps.googleusercontent.com"}

def test_real_google_check_refuses_garbage(monkeypatch):
    from app.services.google_auth import GoogleAuthError, verify_google_token

    monkeypatch.setattr(settings, "google_client_id", "")
    with pytest.raises(GoogleAuthError, match="not set up"):
        verify_google_token("anything")
    monkeypatch.setattr(settings, "google_client_id", "123.apps.googleusercontent.com")
    with pytest.raises(GoogleAuthError):
        verify_google_token("not-a-jwt")

# ---------- deleting a blog ----------

class _Saver:
    def __init__(self):
        self.deleted = []

    def delete_thread(self, thread_id):
        self.deleted.append(thread_id)


def test_owner_can_delete_a_finished_blog(api, tmp_path):
    exported = tmp_path / "blog.md"
    exported.write_text("# x")
    runtime.graph = FakeGraph(values={"exports": {"md": str(exported)}})
    runtime.graph.checkpointer = _Saver()
    alice, bob = api.make_user(), api.make_user("bob@mail.com")
    run_id = api.make_run(alice, "completed")

    assert api.client_for(bob).delete(f"/runs/{run_id}").status_code == 404  # not bob's
    assert api.client_for(alice).delete(f"/runs/{run_id}").status_code == 204
    assert runtime.graph.checkpointer.deleted == [run_id]
    assert not exported.exists()
    assert api.client_for(alice).get(f"/runs/{run_id}").status_code == 404


def test_a_running_blog_cannot_be_deleted(api):
    runtime.graph = FakeGraph()
    user = api.make_user()
    run_id = api.make_run(user, "running")
    assert api.client_for(user).delete(f"/runs/{run_id}").status_code == 409


def test_titles_longer_than_128_are_refused_when_chosen(api):
    runtime.graph = FakeGraph(pause={"type": "choose_output"})
    user = api.make_user()
    run_id = api.make_run(user, "waiting_for_approval")
    r = api.client_for(user).post(f"/runs/{run_id}/resume", json={"title": "x" * 129, "platforms": []})
    assert r.status_code == 422