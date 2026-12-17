"""Each user brings their own AI keys: a writing model (required) and an image model
(optional). Pick a provider and model, test, save, delete any time. Keys are stored
encrypted and never returned."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.ratelimit import rate_limit
from app.db.models import User
from app.db.session import get_session
from app.llm.context import AIConfig, ImageConfig
from app.llm.providers import PROVIDERS, AIKeyError, check_model, list_models
from app.services.ai_settings import (
    IMAGE_PLATFORM,
    delete_ai_config,
    delete_image_config,
    describe,
    describe_image,
    get_ai_config,
    save_ai_config,
    save_image_config,
)
from app.services.images import IMAGE_PROVIDERS, ImageError, check_image_model, list_image_models
from app.services.integrations import get_credentials

router = APIRouter(prefix="/me/ai", tags=["ai"])

ProviderId = Literal["anthropic", "gemini", "openai", "cerebras"]
ImageProviderId = Literal["gemini", "openai"]
# every call here reaches the provider, so keep it from being used as a proxy
key_calls = Depends(rate_limit("ai-key", 40, 3600))


class ModelsRequest(BaseModel):
    provider: ProviderId
    api_key: str | None = Field(default=None, max_length=300)  # empty: use the saved key


class SaveRequest(BaseModel):
    provider: ProviderId
    model: str = Field(min_length=1, max_length=200)
    api_key: str | None = Field(default=None, max_length=300)  # empty: keep the saved key


class ImageModelsRequest(BaseModel):
    provider: ImageProviderId
    api_key: str | None = Field(default=None, max_length=300)
    same_key: bool = False


class ImageSaveRequest(ImageModelsRequest):
    model: str = Field(min_length=1, max_length=200)


def _key(session: Session, user: User, provider: str, api_key: str | None) -> str:
    """The writing key typed in, or the saved one when only the model is being changed."""
    if api_key and api_key.strip():
        return api_key.strip()
    saved = get_ai_config(session, user.id)
    if saved and saved.provider == provider:
        return saved.api_key
    raise HTTPException(422, "Enter your API key.")


def _image_key(session: Session, user: User, body: ImageModelsRequest) -> str:
    """The image key: the writing key ("same key"), the one typed in, or the saved one."""
    name = IMAGE_PROVIDERS[body.provider]
    if body.same_key:
        writing = get_ai_config(session, user.id)
        if writing is None or writing.provider != body.provider:
            raise HTTPException(422, f"Your writing key is for another provider. Enter a {name} key instead.")
        return writing.api_key
    if body.api_key and body.api_key.strip():
        return body.api_key.strip()
    saved = get_credentials(session, user.id, IMAGE_PLATFORM)
    if saved and saved.settings.get("provider") == body.provider and not saved.settings.get("same_key"):
        return saved.secret
    raise HTTPException(422, "Enter your API key.")


# ---------- writing model ----------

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


# ---------- image model (optional) ----------

@router.get("/image")
def my_image_ai(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    return describe_image(session, user.id)


@router.post("/image/models", dependencies=[key_calls])
def image_models(body: ImageModelsRequest, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """The image models this key can use, read live from the provider."""
    try:
        return {"models": list_image_models(body.provider, _image_key(session, user, body))}
    except ImageError as exc:
        raise HTTPException(422, str(exc))


@router.put("/image", dependencies=[key_calls])
def save_image(body: ImageSaveRequest, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """Draw one small test picture with the key and model, then save them."""
    config = ImageConfig(body.provider, body.model.strip(), _image_key(session, user, body))
    try:
        check_image_model(config)
    except ImageError as exc:
        raise HTTPException(422, str(exc))
    save_image_config(session, user.id, config, same_key=body.same_key)
    return describe_image(session, user.id)


@router.delete("/image", status_code=204)
def delete_image(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    if not delete_image_config(session, user.id):
        raise HTTPException(404, "No image model is saved.")
    return Response(status_code=204)