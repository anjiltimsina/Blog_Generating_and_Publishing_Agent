"""Which AI models and keys the current blog run uses.

Each run uses its owner's own keys. The executor sets them for the duration of the run;
LangGraph copies them into every node, including the parallel research workers."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class AIConfig:
    provider: str  # "anthropic" | "gemini" | "openai" | "cerebras"
    model: str
    api_key: str


@dataclass(frozen=True)
class ImageConfig:
    provider: str  # "gemini" | "openai"
    model: str
    api_key: str


class NoAIModel(RuntimeError):
    """No AI key is set for this run."""


_current: ContextVar[AIConfig | None] = ContextVar("current_ai", default=None)
_images: ContextVar[ImageConfig | None] = ContextVar("current_images", default=None)


def current_ai() -> AIConfig:
    config = _current.get()
    if config is None:
        raise NoAIModel("No AI model is set up. Add your key on the Accounts page, then click Continue.")
    return config


def current_images() -> ImageConfig | None:
    """The image model for this run, or None for a text-only blog."""
    return _images.get()


@contextmanager
def use_ai(config: AIConfig, images: ImageConfig | None = None):
    token = _current.set(config)
    image_token = _images.set(images)
    try:
        yield
    finally:
        _images.reset(image_token)
        _current.reset(token)