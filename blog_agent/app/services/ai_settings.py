"""A user's own AI keys, stored like the publishing keys: encrypted, never returned.
"ai" is the writing model (required to make blogs); "ai_image" is the optional image model."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import Run
from app.llm.context import AIConfig, ImageConfig
from app.llm.providers import PROVIDERS
from app.services.images import IMAGE_PROVIDERS
from app.services.integrations import delete_integration, get_credentials, save_integration

AI_PLATFORM = "ai"
IMAGE_PLATFORM = "ai_image"
_SAME_KEY = "(uses the writing key)"  # stored in place of a second copy of the key


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------- writing model ----------

def get_ai_config(session: Session, user_id: str) -> AIConfig | None:
    creds = get_credentials(session, user_id, AI_PLATFORM)
    if creds is None or creds.settings.get("provider") not in PROVIDERS or not creds.settings.get("model"):
        return None
    return AIConfig(creds.settings["provider"], creds.settings["model"], creds.secret)


def describe(session: Session, user_id: str) -> dict:
    """What the Accounts page shows: never the key, only its last four characters."""
    creds = get_credentials(session, user_id, AI_PLATFORM)
    if creds is None:
        return {"connected": False}
    s = creds.settings
    return {
        "connected": True,
        "provider": s.get("provider"),
        "provider_name": PROVIDERS[s["provider"]].name if s.get("provider") in PROVIDERS else s.get("provider"),
        "model": s.get("model"),
        "key_hint": s.get("key_hint"),
        "checked_at": s.get("checked_at"),
    }


def save_ai_config(session: Session, user_id: str, config: AIConfig) -> None:
    settings = {"provider": config.provider, "model": config.model, "key_hint": config.api_key[-4:], "checked_at": _now()}
    save_integration(session, user_id, AI_PLATFORM, settings, config.api_key)


def delete_ai_config(session: Session, user_id: str) -> bool:
    return delete_integration(session, user_id, AI_PLATFORM)


# ---------- image model (optional) ----------

def get_image_config(session: Session, user_id: str) -> ImageConfig | None:
    """None means text-only blogs. "Same key" follows the writing key, so it stops working
    if the writing key is deleted or moved to a provider that can't draw."""
    creds = get_credentials(session, user_id, IMAGE_PLATFORM)
    if creds is None:
        return None
    s = creds.settings
    if s.get("provider") not in IMAGE_PROVIDERS or not s.get("model"):
        return None
    if s.get("same_key"):
        writing = get_ai_config(session, user_id)
        if writing is None or writing.provider != s["provider"]:
            return None
        return ImageConfig(s["provider"], s["model"], writing.api_key)
    return ImageConfig(s["provider"], s["model"], creds.secret)


def describe_image(session: Session, user_id: str) -> dict:
    creds = get_credentials(session, user_id, IMAGE_PLATFORM)
    if creds is None:
        return {"connected": False}
    s = creds.settings
    working = get_image_config(session, user_id) is not None
    return {
        "connected": True,
        "provider": s.get("provider"),
        "provider_name": IMAGE_PROVIDERS.get(s.get("provider"), s.get("provider")),
        "model": s.get("model"),
        "same_key": bool(s.get("same_key")),
        "key_hint": s.get("key_hint"),
        "checked_at": s.get("checked_at"),
        "problem": None if working else "This uses your writing key, which is no longer a key that can make images. Change it or delete it.",
    }


def save_image_config(session: Session, user_id: str, config: ImageConfig, same_key: bool) -> None:
    settings = {
        "provider": config.provider,
        "model": config.model,
        "same_key": same_key,
        "key_hint": config.api_key[-4:],
        "checked_at": _now(),
    }
    save_integration(session, user_id, IMAGE_PLATFORM, settings, _SAME_KEY if same_key else config.api_key)


def delete_image_config(session: Session, user_id: str) -> bool:
    return delete_integration(session, user_id, IMAGE_PLATFORM)


# ---------- for a run ----------

def configs_for_run(session: Session, run_id: str) -> tuple[AIConfig | None, ImageConfig | None]:
    run = session.get(Run, run_id)
    if run is None or not run.user_id:
        return None, None
    return get_ai_config(session, run.user_id), get_image_config(session, run.user_id)