"""Which AI provider, model and key the current blog run uses.

Each run uses its owner's own key. The executor sets it for the duration of the run;
LangGraph copies it into every node, including the parallel research workers."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class AIConfig:
    provider: str  # "cerebras" | "gemini" | "openai"
    model: str
    api_key: str


class NoAIModel(RuntimeError):
    """No AI key is set for this run."""


_current: ContextVar[AIConfig | None] = ContextVar("current_ai", default=None)


def current_ai() -> AIConfig:
    config = _current.get()
    if config is None:
        raise NoAIModel("No AI model is set up. Add your key on the Accounts page, then click Continue.")
    return config


@contextmanager
def use_ai(config: AIConfig):
    token = _current.set(config)
    try:
        yield
    finally:
        _current.reset(token)