import httpx

from app.core.config import settings
from app.services.publishers.base import Publisher, PublishResult


class WordPressPublisher(Publisher):
    name = "wordpress"

    def is_configured(self) -> bool:
        return bool(
            settings.wordpress_url and settings.wordpress_user and settings.wordpress_app_password
        )

    def publish(self, title: str, description: str, markdown: str, html: str) -> PublishResult:
        response = httpx.post(
            f"{settings.wordpress_url.rstrip('/')}/wp-json/wp/v2/posts",
            auth=(settings.wordpress_user, settings.wordpress_app_password),
            json={
                "title": title,
                "content": html,
                "excerpt": description,
                "status": "draft" if settings.publish_as_draft else "publish",
            },
            timeout=30,
        )
        response.raise_for_status()
        return PublishResult(self.name, response.json().get("link"), settings.publish_as_draft)