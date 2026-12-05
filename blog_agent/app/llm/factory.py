from enum import Enum
from functools import lru_cache

from langchain_cerebras import ChatCerebras
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.core.config import settings


class ModelRole(str, Enum):
    fast = "fast"            # customization, keyword optimization, refinement
    strong = "strong"        # planning, blog generation, requested changes
    worker = "worker"        # parallel research workers, consolidation
    evaluator = "evaluator"  # research quality + blog review


# One place to tune each role: which model, how much thinking, how creative.
ROLE_CONFIG = {
    ModelRole.fast:      dict(model=lambda: settings.fast_model,      effort="low",    temperature=0.2),
    ModelRole.strong:    dict(model=lambda: settings.strong_model,    effort="high",   temperature=0.5),
    ModelRole.worker:    dict(model=lambda: settings.worker_model,    effort="medium", temperature=0.3),
    ModelRole.evaluator: dict(model=lambda: settings.evaluator_model, effort="medium", temperature=0.0),
}


@lru_cache
def get_llm(role: ModelRole) -> BaseChatModel:
    cfg = ROLE_CONFIG[role]
    return ChatCerebras(
        model=cfg["model"](),
        api_key=settings.cerebras_api_key,
        temperature=cfg["temperature"],
        reasoning_effort=cfg["effort"],
    )


def get_structured_llm(role: ModelRole, schema: type[BaseModel]):
    """LLM that returns a validated Pydantic object, retrying up to 3 times."""
    return get_llm(role).with_structured_output(schema).with_retry(stop_after_attempt=3)