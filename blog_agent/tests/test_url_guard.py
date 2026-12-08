import pytest

from app.services.url_guard import is_public_http_url


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost:8000/",
        "http://169.254.169.254/latest/meta-data",
        "http://192.168.1.10/",
        "file:///etc/passwd",
        "ftp://example.com/x",
    ],
)
def test_non_public_or_non_http_urls_are_rejected(url):
    assert is_public_http_url(url) is False