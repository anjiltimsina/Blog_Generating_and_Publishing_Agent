from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.services.integrations import Credentials


@dataclass
class PublishResult:
    platform: str
    url: str | None
    draft: bool


@dataclass
class Post:
    title: str
    description: str
    markdown: str
    html: str


class PublisherError(Exception):
    """A problem that is safe to show the user (never contains a secret)."""


class Publisher(ABC):
    name: str

    def clean_settings(self, settings: dict) -> dict:
        """Validate and normalize the non-secret settings before saving. Raise PublisherError."""
        return {}

    @abstractmethod
    def verify(self, creds: Credentials) -> str:
        """Check the credentials work. Returns the account name; raises PublisherError."""

    @abstractmethod
    def publish(self, creds: Credentials, post: Post, draft: bool) -> PublishResult: ...
