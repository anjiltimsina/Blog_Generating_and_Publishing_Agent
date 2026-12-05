import httpx

from app.core.config import settings
from app.services.publishers.base import Publisher, PublishResult


class DevToPublisher(Publisher):
    name = "devto"

    def is_configured(self) -> bool:
        return bool(settings.devto_api_key)

    def publish(self, title: str, description: str, markdown: str, html: str) -> PublishResult:
        response = httpx.post(
            "https://dev.to/api/articles",
            headers={
                "api-key": settings.devto_api_key,
                "accept": "application/vnd.forem.api-v1+json",
            },
            json={
                "article": {
                    "title": title,
                    "body_markdown": markdown,
                    "description": description,
                    "published": not settings.publish_as_draft,
                }
            },
            timeout=30,
        )
        response.raise_for_status()
        return PublishResult(self.name, response.json().get("url"), settings.publish_as_draft)