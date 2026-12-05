from app.graph.state import merge_results, merge_sources
from app.schemas.blog import ResearchResult


def test_merge_keeps_both_and_overwrites_retries():
    a = {"t1": ResearchResult(sub_topic_id="t1", attempts=1)}
    b = {"t2": ResearchResult(sub_topic_id="t2", attempts=1)}
    merged = merge_results(a, b)
    assert set(merged) == {"t1", "t2"}

    retry = {"t1": ResearchResult(sub_topic_id="t1", attempts=2)}
    assert merge_results(merged, retry)["t1"].attempts == 2

def test_merge_sources_dedupes_and_keeps_order():
    a = [{"url": "http://a.com"}]
    b = [{"url": "http://b.com"}, {"url": "http://a.com"}]
    assert [s["url"] for s in merge_sources(a, b)] == ["http://a.com", "http://b.com"]