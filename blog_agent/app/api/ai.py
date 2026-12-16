"""Each user brings their own AI key: pick a provider and model, test it, save it,
delete it any time. Keys are stored encrypted and never returned."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.ratelimit import rate_limit
from app.db.models import User
from app.db.session import get_session
from app.llm.context import AIConfig
from app.llm.providers import PROVIDERS, AIKeyError, check_model, list_models
from app.services.ai_settings import delete_ai_config, describe, get_ai_config, save_ai_config

router = APIRouter(prefix="/me/ai", tags=["ai"])

ProviderId = Literal["gemini", "cerebras", "openai"]
# every call here reaches the provider, so keep it from being used as a proxy
key_calls = Depends(rate_limit("ai-key", 30, 3600))


class ModelsRequest(BaseModel):
    provider: ProviderId
    api_key: str | None = Field(default=None, max_length=300)  # empty: use the saved key


class SaveRequest(BaseModel):
    provider: ProviderId
    model: str = Field(min_length=1, max_length=200)
    api_key: str | None = Field(default=None, max_length=300)  # empty: keep the saved key


def _key(session: Session, user: User, provider: str, api_key: str | None) -> str:
    """The key typed in, or the saved one when only the model is being changed."""
    if api_key and api_key.strip():
        return api_key.strip()
    saved = get_ai_config(session, user.id)
    if saved and saved.provider == provider:
        return saved.api_key
    raise HTTPException(422, "Enter your API key.")


@router.get("")
def my_ai(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return describe(session, user.id)


@router.get("/providers")
def providers():
    return [{"id": pid, "name": p.name, "key_page": p.key_page} for pid, p in PROVIDERS.items()]


@router.post("/models", dependencies=[key_calls])
def models(body: ModelsRequest, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """The text models this key can use, read live from the provider."""
    try:
        return {"models": list_models(body.provider, _key(session, user, body.provider, body.api_key))}
    except AIKeyError as exc:
        raise HTTPException(422, str(exc))


@router.put("", dependencies=[key_calls])
def save(body: SaveRequest, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """Test the key and model with one tiny request, then save them."""
    config = AIConfig(body.provider, body.model.strip(), _key(session, user, body.provider, body.api_key))
    try:
        check_model(config.provider, config.model, config.api_key)
    except AIKeyError as exc:
        raise HTTPException(422, str(exc))
    save_ai_config(session, user.id, config)
    return describe(session, user.id)


@router.delete("", status_code=204)
def delete(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    if not delete_ai_config(session, user.id):
        raise HTTPException(404, "No AI key is saved.")
    return Response(status_code=204)