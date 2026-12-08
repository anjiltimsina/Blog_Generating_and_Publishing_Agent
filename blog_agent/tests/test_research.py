import pytest
from langgraph.types import Send

from app.core.config import settings
from app.graph.nodes import research
from app.graph.nodes.sources import number_sources
from app.schemas.blog import Verdict

SUB = {"id": "t1", "title": "Solar", "description": "desc"}


def _patch(monkeypatch, scores):
    scores = iter(scores)
    monkeypatch.setattr(research, "_write_query", lambda *a: "q")
    monkeypatch.setattr(
        research, "search_web", lambda q, d: [{"title": "T", "url": "http://x.com", "content": "c"}]
    )
    monkeypatch.setattr(research, "_refine", lambda *a: "notes")
    monkeypatch.setattr(
        research, "_evaluate", lambda *a: Verdict(score=next(scores), feedback="weak")
    )


def test_stops_as_soon_as_quality_passes(monkeypatch):
    _patch(monkeypatch, [0.4, 0.9, 0.9])
    result = research.research_sub_topic("topic", SUB)
    assert result["attempts"] == 2 and result["quality_score"] == 0.9


def test_keeps_best_attempt_when_never_good_enough(monkeypatch):
    _patch(monkeypatch, [0.2, 0.5, 0.3])
    result = research.research_sub_topic("topic", SUB)
    assert result["attempts"] == 3 and result["quality_score"] == 0.5

@pytest.fixture(autouse=True)
def _no_wait(monkeypatch):
    monkeypatch.setattr(settings, "research_retry_wait_seconds", 0)


def test_a_temporary_error_is_retried(monkeypatch):
    _patch(monkeypatch, [0.9])
    calls = {"n": 0}

    def flaky_search(q, d):
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("slow")
        return [{"title": "T", "url": "http://x.com", "content": "c"}]

    monkeypatch.setattr(research, "search_web", flaky_search)
    result = research.research_sub_topic("topic", SUB)
    assert result["quality_score"] == 0.9 and calls["n"] == 2


def test_a_failed_attempt_keeps_the_earlier_result(monkeypatch):
    monkeypatch.setattr(settings, "research_call_retries", 0)
    _patch(monkeypatch, [0.5])
    verdicts = iter([Verdict(score=0.5, feedback="weak")])

    def evaluate(*a):
        try:
            return next(verdicts)
        except StopIteration:
            raise ValueError("bad JSON from the model")

    monkeypatch.setattr(research, "_evaluate", evaluate)
    result = research.research_sub_topic("topic", SUB)
    assert result["quality_score"] == 0.5 and result["attempts"] == 3


def test_worker_reports_failure_only_when_every_attempt_fails(monkeypatch):
    monkeypatch.setattr(settings, "research_call_retries", 0)
    _patch(monkeypatch, [])
    monkeypatch.setattr(research, "search_web", lambda q, d: (_ for _ in ()).throw(TimeoutError()))
    out = research.research_worker({"topic": "t", "sub_topic": SUB, "depth": "low", "keywords": []})
    assert out["research_results"]["t1"]["content"] == ""
    assert "Research failed" in out["warnings"][0]

def test_fan_out_one_send_per_sub_topic():
    state = {
        "topic": "t",
        "sub_topics": [
            {"id": "t1", "title": "a", "description": ""},
            {"id": "t2", "title": "b", "description": ""},
        ],
    }
    sends = research.fan_out_research(state)
    assert len(sends) == 2
    assert all(isinstance(s, Send) and s.node == "research_worker" for s in sends)


def test_number_sources_renumbers_globally():
    state = {
        "sources": [{"url": "http://user.com", "title": ""}],
        "sub_topics": [{"id": "t1"}, {"id": "t2"}],
        "research_results": {
            "t1": {
                "content": "fact [1] and [2]",
                "sources": [
                    {"url": "http://a.com", "title": ""},
                    {"url": "http://user.com", "title": ""},
                ],
            },
            "t2": {"content": "other [1]", "sources": [{"url": "http://a.com", "title": ""}]},
        },
    }
    out = number_sources(state)
    assert [s["url"] for s in out["sources"]] == ["http://user.com", "http://a.com"]
    assert out["research_results"]["t1"]["content"] == "fact [2] and [1]"
    assert out["research_results"]["t2"]["content"] == "other [2]"

def test_number_sources_handles_fullwidth_brackets():
    state = {
        "sources": [{"url": "http://user.com", "title": ""}],
        "sub_topics": [{"id": "t1"}],
        "research_results": {
            "t1": {"content": "fact 【1】", "sources": [{"url": "http://a.com", "title": ""}]}
        },
    }
    out = number_sources(state)
    assert out["research_results"]["t1"]["content"] == "fact [2]"