from urllib.parse import urlparse

import httpx

from app.services.integrations import Credentials
from app.services.publishers.base import Post, Publisher, PublisherError, PublishResult
from app.services.url_guard import is_public_http_url


class WordPressPublisher(Publisher):
    name = "wordpress"

    def clean_settings(self, settings: dict) -> dict:
        url = (settings.get("url") or "").strip().rstrip("/")
        username = (settings.get("username") or "").strip()
        if not url or not username:
            raise PublisherError("WordPress needs the site URL and your username.")
        if urlparse(url).scheme != "https":
            raise PublisherError("The WordPress URL must start with https://")
        return {"url": url, "username": username}

    def _api(self, creds: Credentials, path: str) -> str:
        url = creds.settings["url"]
        # checked on every call, not just when saving: DNS can change later
        if not is_public_http_url(url) or urlparse(url).scheme != "https":
            raise PublisherError("The WordPress URL must be a public https:// website.")
        return f"{url}/wp-json/wp/v2/{path}"

    def _auth(self, creds: Credentials) -> tuple[str, str]:
        return (creds.settings["username"], creds.secret)

    def verify(self, creds: Credentials) -> str:
        endpoint = self._api(creds, "users/me")
        try:
            # redirects are not followed (httpx default), so the site can't bounce us elsewhere
            response = httpx.get(endpoint, auth=self._auth(creds), timeout=15)
        except httpx.HTTPError:
            raise PublisherError("Could not reach that WordPress site.") from None
        if response.status_code in (401, 403):
            raise PublisherError("WordPress rejected the username or application password.")
        if response.status_code == 404:
            raise PublisherError("No WordPress REST API found at that URL.")
        if response.status_code != 200:
            raise PublisherError(f"WordPress answered with status {response.status_code}.")
        try:
            return response.json().get("name") or creds.settings["username"]
        except ValueError:
            raise PublisherError("That URL did not answer like a WordPress site.") from None

    def publish(self, creds: Credentials, post: Post, draft: bool) -> PublishResult:
        response = httpx.post(
            self._api(creds, "posts"),
            auth=self._auth(creds),
            json={
                "title": post.title,
                "content": post.html,
                "excerpt": post.description,
                "status": "draft" if draft else "publish",
            },
            timeout=30,
        )
        response.raise_for_status()
        return PublishResult(self.name, response.json().get("link"), draft)
