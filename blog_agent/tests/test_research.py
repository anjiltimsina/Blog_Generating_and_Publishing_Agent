from app.graph.nodes import research
from app.schemas.blog import Verdict

SUB = {"id": "t1", "title": "Solar", "description": "desc"}


def _patch(monkeypatch, scores):
    scores = iter(scores)
    monkeypatch.setattr(research, "_write_query", lambda *a: "q")
    monkeypatch.setattr(research, "search_web", lambda q, d: [{"title": "T", "url": "http://x.com", "content": "c"}])
    monkeypatch.setattr(research, "_refine", lambda *a: "notes")
    monkeypatch.setattr(research, "_evaluate", lambda *a: Verdict(score=next(scores), feedback="weak"))


def test_stops_as_soon_as_quality_passes(monkeypatch):
    _patch(monkeypatch, [0.4, 0.9, 0.9])
    result = research.research_sub_topic("topic", SUB)
    assert result["attempts"] == 2 and result["quality_score"] == 0.9


def test_keeps_best_attempt_when_never_good_enough(monkeypatch):
    _patch(monkeypatch, [0.2, 0.5, 0.3])
    result = research.research_sub_topic("topic", SUB)
    assert result["attempts"] == 3 and result["quality_score"] == 0.5