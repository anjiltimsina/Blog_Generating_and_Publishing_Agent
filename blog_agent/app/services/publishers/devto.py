import httpx

from app.services.integrations import Credentials
from app.services.publishers.base import Post, Publisher, PublisherError, PublishResult
from app.services.blog_format import shorten_title
from app.services.integrations import Credentials

API = "https://dev.to/api"
TITLE_LIMIT = 128  # dev.to refuses longer titles
ACCEPT = "application/vnd.forem.api-v1+json"


class DevToPublisher(Publisher):
    name = "devto"

    def _headers(self, creds: Credentials) -> dict:
        return {"api-key": creds.secret, "accept": ACCEPT}

    def verify(self, creds: Credentials) -> str:
        try:
            response = httpx.get(f"{API}/users/me", headers=self._headers(creds), timeout=15)
        except httpx.HTTPError:
            raise PublisherError("Could not reach dev.to. Try again in a moment.") from None
        if response.status_code == 401:
            raise PublisherError("dev.to rejected this API key.")
        if response.status_code != 200:
            raise PublisherError(f"dev.to answered with status {response.status_code}.")
        return response.json().get("username") or "dev.to account"

    def publish(self, creds: Credentials, post: Post, draft: bool) -> PublishResult:
        response = httpx.post(
            f"{API}/articles",
            headers=self._headers(creds),
            json={
                "article": {
                    "title": shorten_title(post.title, TITLE_LIMIT),  # safety net for older blogs
                    "body_markdown": post.markdown,
                    "description": post.description,
                    "published": not draft,
                }
            },
            timeout=30,
        )
        if response.status_code in (400, 422):
            # dev.to says why it refused the article; pass that on instead of a bare status code
            try:
                reason = response.json().get("error") or response.text
            except ValueError:
                reason = response.text
            raise PublisherError(f"dev.to refused the article: {str(reason)[:300]}")
        if response.status_code == 401:
            raise PublisherError("dev.to rejected the API key. Reconnect dev.to on the Accounts page.")
        response.raise_for_status()
        return PublishResult(self.name, response.json().get("url"), draft)