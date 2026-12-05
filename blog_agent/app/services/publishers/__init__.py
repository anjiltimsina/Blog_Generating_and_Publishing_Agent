from app.services.publishers.base import Publisher, PublishResult
from app.services.publishers.devto import DevToPublisher
from app.services.publishers.wordpress import WordPressPublisher

PUBLISHERS: dict[str, Publisher] = {p.name: p for p in (DevToPublisher(), WordPressPublisher())}


def available_platforms() -> list[str]:
    """Only platforms whose credentials are set in .env."""
    return [name for name, p in PUBLISHERS.items() if p.is_configured()]