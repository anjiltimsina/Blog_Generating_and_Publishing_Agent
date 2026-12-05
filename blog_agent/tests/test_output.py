from app.core.config import settings
from app.graph.nodes import output
from app.services.blog_format import extract_title, prepare_for_publishing, slugify
from app.services.publishers.base import Publisher, PublishResult

MD = "# My Blog\n\nIntro [1].\n\n[[IMAGE: a pump]]\n\n![x](images/a.png)\n\nMore.\n"
STATE = {
    "draft_markdown": MD,
    "publish_title": "My Blog",
    "publish_description": "d",
    "publish_platforms": ["fake"],
}


class FakePublisher(Publisher):
    name = "fake"

    def __init__(self, fail=False):
        self.fail, self.received = fail, None

    def is_configured(self):
        return True

    def publish(self, title, description, markdown, html):
        if self.fail:
            raise RuntimeError("down")
        self.received = markdown
        return PublishResult("fake", "http://x/1", True)


def test_title_and_slug():
    assert extract_title(MD) == "My Blog"
    assert slugify("Solar Energy: Nepal's Rural Revolution!") == "solar-energy-nepal-s-rural-revolution"


def test_prepare_strips_title_slots_and_local_images():
    cleaned, had_local = prepare_for_publishing(MD)
    assert "# My Blog" not in cleaned and "[[IMAGE" not in cleaned and "images/a.png" not in cleaned
    assert had_local and "Intro [1]." in cleaned and "More." in cleaned


def test_publish_sends_cleaned_content(monkeypatch):
    fake = FakePublisher()
    monkeypatch.setitem(output.PUBLISHERS, "fake", fake)
    out = output.publish_to_platforms(STATE)
    assert out["published"] == [{"platform": "fake", "url": "http://x/1", "draft": True}]
    assert "[[IMAGE" not in fake.received
    assert out["warnings"]  # local images were left out


def test_failed_platform_is_a_warning_not_a_crash(monkeypatch):
    monkeypatch.setitem(output.PUBLISHERS, "fake", FakePublisher(fail=True))
    out = output.publish_to_platforms(STATE)
    assert out["published"] == [] and any("fake" in w for w in out["warnings"])


def test_unknown_platform_is_reported():
    out = output.publish_to_platforms({**STATE, "publish_platforms": ["nope"]})
    assert out["published"] == [] and any("nope" in w for w in out["warnings"])


def test_download_only_publishes_nothing():
    out = output.publish_to_platforms({**STATE, "publish_platforms": []})
    assert out["published"] == []


def test_export_writes_md_and_html(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "exports_dir", str(tmp_path))
    state = {
        "draft_markdown": "# T\n\nhi",
        "draft_html": "<h1>T</h1>",
        "publish_title": "My Blog",
        "publish_description": "d",
    }
    output.export_files(state)
    assert (tmp_path / "my-blog.md").read_text(encoding="utf-8") == "# T\n\nhi"
    assert "<title>My Blog</title>" in (tmp_path / "my-blog.html").read_text(encoding="utf-8")