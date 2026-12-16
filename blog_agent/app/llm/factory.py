import json
import re
from enum import Enum
from functools import lru_cache

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel

from app.llm.context import current_ai
from app.llm.providers import build_chat_model


class ModelRole(str, Enum):
    fast = "fast"            # customization, keyword optimization, refinement
    strong = "strong"        # planning, blog generation, requested changes
    worker = "worker"        # parallel research workers, consolidation
    evaluator = "evaluator"  # research quality + blog review


# Every role uses the run owner's one chosen model; only how creative it is changes.
ROLE_CONFIG = {
    ModelRole.fast:      dict(effort="low",    temperature=0.2),
    ModelRole.strong:    dict(effort="high",   temperature=0.5),
    ModelRole.worker:    dict(effort="medium", temperature=0.3),
    ModelRole.evaluator: dict(effort="medium", temperature=0.0),
}


@lru_cache(maxsize=64)
def _model(provider: str, model: str, api_key: str, role: ModelRole) -> BaseChatModel:
    cfg = ROLE_CONFIG[role]
    return build_chat_model(provider, model, api_key, temperature=cfg["temperature"], effort=cfg["effort"])


def get_llm(role: ModelRole) -> BaseChatModel:
    """The chat model for this role, on the key of the user whose blog is running."""
    ai = current_ai()
    return _model(ai.provider, ai.model, ai.api_key, role)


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