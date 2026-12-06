import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import runs as runs_api
from app.api.runtime import runtime
from app.db.models import Run
from app.db.session import Base, get_session


class _Interrupt:
    def __init__(self, value):
        self.value = value


class _Task:
    def __init__(self, value):
        self.interrupts = (_Interrupt(value),)


class _Snapshot:
    def __init__(self, pause, next_nodes):
        self.values = {}
        self.tasks = (_Task(pause),) if pause else ()
        self.next = next_nodes


class FakeGraph:
    def __init__(self, pause=None, next_nodes=("x",)):
        self.pause, self.next_nodes = pause, next_nodes

    def get_state(self, config):
        return _Snapshot(self.pause, self.next_nodes)


@pytest.fixture
def client(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI()
    app.include_router(runs_api.router)

    def override():
        with Session() as session:
            yield session

    app.dependency_overrides[get_session] = override

    saved = (runtime.graph, runtime.session_factory)
    runtime.graph, runtime.session_factory = FakeGraph(), Session
    started = []
    monkeypatch.setattr(runs_api, "execute", lambda run_id, graph_input: started.append((run_id, graph_input)))
    yield TestClient(app), Session, started
    runtime.graph, runtime.session_factory = saved


def _make_run(Session, status):
    with Session() as session:
        run = Run(topic="t", status=status)
        session.add(run)
        session.commit()
        return run.id


def test_unknown_run_is_404(client):
    c, _, _ = client
    assert c.get("/runs/nope").status_code == 404


def test_start_run_returns_202_and_schedules_the_graph(client):
    c, _, started = client
    r = c.post("/runs", data={"topic": "Solar in Nepal", "num_sections": "3"})
    assert r.status_code == 202
    assert started[0][0] == r.json()["run_id"]
    assert started[0][1]["num_sections"] == 3


def test_start_run_rejects_a_fake_pdf(client):
    c, _, started = client
    r = c.post(
        "/runs",
        data={"topic": "Solar in Nepal"},
        files={"pdfs": ("x.pdf", b"not a pdf", "application/pdf")},
    )
    assert r.status_code == 422 and not started


def test_start_run_rejects_bad_input(client):
    c, _, _ = client
    assert c.post("/runs", data={"topic": "ab"}).status_code == 422
    assert c.post("/runs", data={"topic": "Solar in Nepal", "num_sections": "99"}).status_code == 422


def test_resume_is_refused_while_the_run_is_working(client):
    c, Session, _ = client
    run_id = _make_run(Session, "running")
    assert c.post(f"/runs/{run_id}/resume", json={"approved": True}).status_code == 409


def test_resume_validates_the_answer_and_blocks_double_resume(client):
    c, Session, started = client
    runtime.graph = FakeGraph(pause={"type": "review_blog"})
    run_id = _make_run(Session, "waiting_for_approval")

    assert c.post(f"/runs/{run_id}/resume", json={"action": "dance"}).status_code == 422
    assert not started

    assert c.post(f"/runs/{run_id}/resume", json={"action": "approve"}).status_code == 202
    assert len(started) == 1
    assert c.post(f"/runs/{run_id}/resume", json={"action": "approve"}).status_code == 409


def test_only_failed_runs_can_be_retried(client):
    c, Session, _ = client
    run_id = _make_run(Session, "completed")
    assert c.post(f"/runs/{run_id}/retry").status_code == 409