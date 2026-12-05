from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PublishResult:
    platform: str
    url: str | None
    draft: bool


class Publisher(ABC):
    name: str

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def publish(self, title: str, description: str, markdown: str, html: str) -> PublishResult: ...