from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.runtime import runtime
from app.db.models import Run
from app.db.session import Base
from app.graph.nodes import research
from app.schemas.blog import Verdict
from app.services.progress import report, research_progress

SUB = {"id": "t1", "title": "Solar homes", "description": "d"}


def _session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def test_research_reports_each_step(monkeypatch):
    scores = iter([0.4, 0.9])
    monkeypatch.setattr(research, "_write_query", lambda *a: "solar price nepal")
    monkeypatch.setattr(research, "search_web", lambda q, d: [{"title": "T", "url": "http://x.com", "content": "c"}])
    monkeypatch.setattr(research, "_refine", lambda *a: "notes")
    monkeypatch.setattr(research, "_evaluate", lambda *a: Verdict(score=next(scores), feedback="weak"))
    events = []
    research.research_sub_topic("topic", SUB, on_event=lambda kind, **d: events.append((kind, d)))
    assert [k for k, _ in events] == ["query", "sources", "scored", "query", "sources", "scored"]
    assert events[0][1] == {"query": "solar price nepal", "attempt": 1}
    assert events[1][1] == {"count": 1}


def test_progress_folds_events_into_one_card_per_section(monkeypatch):
    factory = _session_factory()
    monkeypatch.setattr(runtime, "session_factory", factory)
    with factory() as s:
        s.add(Run(id="r1", topic="t"))
        s.commit()
    report("r1", "query", "t1", query="solar price nepal", attempt=1)
    report("r1", "sources", "t1", count=5)
    report("r1", "scored", "t1", score=0.82)
    report("r1", "done", "t1", score=0.82)
    report("r1", "query", "t2", query="solar pumps", attempt=2)
    report("r1", "writing")
    report(None, "query", "t1", query="ignored without a run id")

    subs = [SUB, {"id": "t2", "title": "Irrigation"}, {"id": "t3", "title": "Schools"}]
    with factory() as s:
        out = research_progress(s, "r1", subs)
    t1, t2, t3 = out["sections"]
    assert t1 == {"id": "t1", "title": "Solar homes", "status": "done", "query": "solar price nepal",
                  "sources": 5, "score": 0.82, "attempt": 1}
    assert t2["status"] == "searching" and t2["attempt"] == 2
    assert t3["status"] == "waiting"
    assert out["writing"] is True


def test_report_never_breaks_a_run(monkeypatch):
    def broken():
        raise RuntimeError("database down")

    monkeypatch.setattr(runtime, "session_factory", broken)
    report("r1", "query", "t1", query="x")  # must not raise