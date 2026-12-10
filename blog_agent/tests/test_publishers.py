import httpx
import pytest

from app.services.integrations import Credentials
from app.services.publishers import devto, wordpress
from app.services.publishers.base import PublisherError

WP = wordpress.WordPressPublisher()
DEV = devto.DevToPublisher()


def _fake_get(status, body=None, calls=None):
    def get(url, **kwargs):
        if calls is not None:
            calls.append((url, kwargs))
        return httpx.Response(status, json=body or {}, request=httpx.Request("GET", url))
    return get


@pytest.mark.parametrize(
    "settings",
    [
        {"url": "http://myblog.com", "username": "me"},  # not https
        {"url": "https://myblog.com", "username": ""},
        {"url": "", "username": "me"},
    ],
)
def test_wordpress_settings_are_validated(settings):
    with pytest.raises(PublisherError):
        WP.clean_settings(settings)


def test_wordpress_settings_are_normalized():
    assert WP.clean_settings({"url": " https://myblog.com/ ", "username": " me "}) == {
        "url": "https://myblog.com",
        "username": "me",
    }


@pytest.mark.parametrize("url", ["https://localhost", "https://127.0.0.1", "https://192.168.1.5"])
def test_wordpress_never_calls_internal_addresses(monkeypatch, url):
    calls = []
    monkeypatch.setattr(wordpress.httpx, "get", _fake_get(200, calls=calls))
    with pytest.raises(PublisherError, match="public"):
        WP.verify(Credentials("wordpress", {"url": url, "username": "me"}, "pw"))
    assert calls == []


def test_wordpress_verify_ok_and_wrong_password(monkeypatch):
    monkeypatch.setattr(wordpress, "is_public_http_url", lambda url: True)
    creds = Credentials("wordpress", {"url": "https://myblog.com", "username": "me"}, "pw")

    calls = []
    monkeypatch.setattr(wordpress.httpx, "get", _fake_get(200, {"name": "Anjil"}, calls))
    assert WP.verify(creds) == "Anjil"
    url, kwargs = calls[0]
    assert url == "https://myblog.com/wp-json/wp/v2/users/me" and kwargs["auth"] == ("me", "pw")

    monkeypatch.setattr(wordpress.httpx, "get", _fake_get(401))
    with pytest.raises(PublisherError, match="rejected"):
        WP.verify(creds)


def test_devto_verify(monkeypatch):
    creds = Credentials("devto", {}, "key-123")
    calls = []
    monkeypatch.setattr(devto.httpx, "get", _fake_get(200, {"username": "anjil"}, calls))
    assert DEV.verify(creds) == "anjil"
    assert calls[0][1]["headers"]["api-key"] == "key-123"

    monkeypatch.setattr(devto.httpx, "get", _fake_get(401))
    with pytest.raises(PublisherError, match="rejected"):
        DEV.verify(creds)


def test_error_messages_never_contain_the_secret(monkeypatch):
    monkeypatch.setattr(devto.httpx, "get", _fake_get(500))
    with pytest.raises(PublisherError) as exc:
        DEV.verify(Credentials("devto", {}, "super-secret-key"))
    assert "super-secret-key" not in str(exc.value)

def test_devto_refusal_reason_is_shown(monkeypatch):
    def post(url, **kwargs):
        return httpx.Response(
            422, json={"error": "Title is too long", "status": 422}, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(devto.httpx, "post", post)
    from app.services.publishers.base import Post

    with pytest.raises(PublisherError, match="Title is too long"):
        DEV.publish(Credentials("devto", {}, "k"), Post("t", "d", "body", "<p>body</p>"), draft=True)

def test_devto_gets_a_title_cut_at_a_whole_word(monkeypatch):
    sent = {}

    def post(url, **kwargs):
        sent.update(kwargs["json"]["article"])
        return httpx.Response(201, json={"url": "https://dev.to/x"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(devto.httpx, "post", post)
    from app.services.publishers.base import Post

    long_title = "How solar energy is changing rural Nepal " * 5  # about 200 characters
    DEV.publish(Credentials("devto", {}, "k"), Post(long_title, "d", "body", "<p>b</p>"), draft=True)
    assert len(sent["title"]) <= 128
    assert long_title.startswith(sent["title"]) and not sent["title"].endswith(" ")


def test_shorten_title_keeps_short_titles():
    from app.services.blog_format import shorten_title

    assert shorten_title("Solar in Nepal", 128) == "Solar in Nepal"
    assert shorten_title("one two three", 9) == "one two"