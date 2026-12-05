from app.services import reference


def test_falls_back_to_tavily(monkeypatch):
    monkeypatch.setattr(reference, "_extract_with_trafilatura", lambda url: None)
    monkeypatch.setattr(reference, "_extract_with_tavily", lambda url: "fallback text")
    assert reference.extract_url_text("http://example.com") == "fallback text"


def test_returns_none_when_both_fail(monkeypatch):
    def boom(url):
        raise RuntimeError("blocked")

    monkeypatch.setattr(reference, "_extract_with_trafilatura", boom)
    monkeypatch.setattr(reference, "_extract_with_tavily", lambda url: None)
    assert reference.extract_url_text("http://example.com") is None