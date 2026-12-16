"""A user's own AI provider, model and key. Stored like the publishing keys: encrypted,
never returned. Saved as the special integration "ai"."""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.db.models import Run
from app.llm.context import AIConfig
from app.llm.providers import PROVIDERS
from app.services.integrations import delete_integration, get_credentials, save_integration

AI_PLATFORM = "ai"


def get_ai_config(session: Session, user_id: str) -> AIConfig | None:
    creds = get_credentials(session, user_id, AI_PLATFORM)
    if creds is None or creds.settings.get("provider") not in PROVIDERS or not creds.settings.get("model"):
        return None
    return AIConfig(creds.settings["provider"], creds.settings["model"], creds.secret)


def ai_config_for_run(session: Session, run_id: str) -> AIConfig | None:
    run = session.get(Run, run_id)
    return get_ai_config(session, run.user_id) if run and run.user_id else None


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
    settings = {
        "provider": config.provider,
        "model": config.model,
        "key_hint": config.api_key[-4:],
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
    save_integration(session, user_id, AI_PLATFORM, settings, config.api_key)


def delete_ai_config(session: Session, user_id: str) -> bool:
    return delete_integration(session, user_id, AI_PLATFORM)