from app.services.publishers.base import Post, Publisher, PublisherError, PublishResult
from app.services.publishers.devto import DevToPublisher
from app.services.publishers.wordpress import WordPressPublisher

PUBLISHERS: dict[str, Publisher] = {p.name: p for p in (DevToPublisher(), WordPressPublisher())}
