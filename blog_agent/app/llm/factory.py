from enum import Enum
from functools import lru_cache
import json
import re
from langchain_cerebras import ChatCerebras
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel
from langchain_core.runnables import RunnableLambda  # add to imports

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


def _extract_json(text: str) -> str:
    """Pull the JSON object out of a reply, ignoring prose or code fences."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in model output")
    return match.group(0)


def get_structured_llm(role: ModelRole, schema: type[BaseModel]):
    """Returns a runnable: prompt (str) -> validated `schema` instance.
    Asks for plain JSON, parses it with Pydantic, retries up to 3 times on any failure."""
    llm = get_llm(role)
    instructions = (
        "Respond with ONLY a JSON object that matches this JSON schema. "
        "No explanation, no code fences.\n" + json.dumps(schema.model_json_schema())
    )

    def run(prompt: str):
        text = llm.invoke(f"{prompt}\n\n{instructions}").text
        return schema.model_validate_json(_extract_json(text))

    return RunnableLambda(run).with_retry(stop_after_attempt=3)