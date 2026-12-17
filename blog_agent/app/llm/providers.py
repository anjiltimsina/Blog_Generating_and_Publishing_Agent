"""The AI providers users can bring their own key for: building a chat model,
listing the models a key can use, and checking a key before it is saved."""
from dataclasses import dataclass

import httpx
from langchain_core.language_models import BaseChatModel


@dataclass(frozen=True)
class Provider:
    name: str
    models_url: str
    key_page: str


PROVIDERS: dict[str, Provider] = {
    "anthropic": Provider("Claude", "https://api.anthropic.com/v1/models", "https://platform.claude.com/settings/keys"),
    "gemini": Provider("Google Gemini", "https://generativelanguage.googleapis.com/v1beta/models", "https://aistudio.google.com/apikey"),
    "cerebras": Provider("Cerebras", "https://api.cerebras.ai/v1/models", "https://cloud.cerebras.ai"),
    "openai": Provider("OpenAI", "https://api.openai.com/v1/models", "https://platform.openai.com/api-keys"),
}

# OpenAI lists every model it has; only chat models can write a blog
_OPENAI_CHAT_PREFIXES = ("gpt-", "o1", "o3", "o4", "chatgpt")
_NOT_FOR_TEXT = ("embedding", "tts", "whisper", "dall-e", "audio", "realtime", "image", "transcribe",
                 "moderation", "search", "imagen", "veo", "aqa", "live", "computer-use", "nano-banana", "lyria")
ANTHROPIC_VERSION = "2023-06-01"


class AIKeyError(Exception):
    """A problem that is safe to show the user (never contains the key)."""


def _hide(text: str, api_key: str) -> str:
    return text.replace(api_key, "[your key]") if api_key else text


def _is_reasoning_openai(model: str) -> bool:
    """OpenAI reasoning models (o-series, GPT-5) only accept the default temperature."""
    return model.startswith(("o1", "o3", "o4", "gpt-5"))


def build_chat_model(provider: str, model: str, api_key: str, temperature: float, effort: str) -> BaseChatModel:
    if provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        # Claude's default reply limit is short for a whole blog. Newer Claude models set
        # their own sampling, so no temperature is sent.
        return ChatAnthropic(
            model=model, api_key=api_key, max_tokens=8192 if "claude-3" in model else 16000,
            max_retries=2, default_request_timeout=180,
        )
    if provider == "cerebras":
        from langchain_cerebras import ChatCerebras

        extra = {"reasoning_effort": effort} if "gpt-oss" in model else {}  # only gpt-oss takes it
        return ChatCerebras(model=model, api_key=api_key, temperature=temperature, max_retries=2, **extra)
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model, google_api_key=api_key, temperature=temperature, max_retries=2, timeout=120
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        extra = {} if _is_reasoning_openai(model) else {"temperature": temperature}
        return ChatOpenAI(model=model, api_key=api_key, max_retries=2, timeout=120, **extra)
    raise AIKeyError(f"Unknown provider: {provider}")


def list_models(provider: str, api_key: str) -> list[str]:
    """Text models this key can use, newest names first where the provider sorts them."""
    spec = PROVIDERS.get(provider)
    if spec is None:
        raise AIKeyError(f"Unknown provider: {provider}")
    if provider == "gemini":
        headers, params = {"x-goog-api-key": api_key}, {"pageSize": 1000}
    elif provider == "anthropic":
        headers, params = {"x-api-key": api_key, "anthropic-version": ANTHROPIC_VERSION}, {"limit": 1000}
    else:
        headers, params = {"Authorization": f"Bearer {api_key}"}, None
    try:
        response = httpx.get(spec.models_url, headers=headers, params=params, timeout=20)
    except httpx.HTTPError:
        raise AIKeyError(f"Could not reach {spec.name}. Try again in a moment.") from None
    if response.status_code in (400, 401, 403):
        raise AIKeyError(f"{spec.name} rejected this API key.")
    if response.status_code != 200:
        raise AIKeyError(f"{spec.name} answered with status {response.status_code}.")

    data = response.json()
    if provider == "gemini":
        names = [
            m["name"].removeprefix("models/")
            for m in data.get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
        ]
    else:
        names = [m["id"] for m in data.get("data", [])]
        if provider == "openai":
            names = [n for n in names if n.startswith(_OPENAI_CHAT_PREFIXES)]
    names = [n for n in names if not any(word in n for word in _NOT_FOR_TEXT)]
    if provider == "anthropic":
        return list(dict.fromkeys(names))  # Claude lists its newest models first
    return sorted(set(names))


def check_model(provider: str, model: str, api_key: str) -> None:
    """One tiny request: the key works and the model can answer in JSON, which planning,
    research and review all need. Raises AIKeyError with a reason the user can act on."""
    from app.llm.factory import _extract_json

    name = PROVIDERS[provider].name
    try:
        reply = build_chat_model(provider, model, api_key, temperature=0.0, effort="low").invoke(
            'Reply with ONLY this JSON object and nothing else: {"ok": true}'
        )
        _extract_json(reply.text)
    except AIKeyError:
        raise
    except ValueError:
        raise AIKeyError(f"{model} answered, but not in the JSON format the agent needs. Pick another model.") from None
    except Exception as exc:
        text = _hide(str(exc), api_key)
        lowered = text.lower()
        if any(w in lowered for w in ("401", "403", "unauthorized", "invalid api key", "api key not valid", "permission")):
            raise AIKeyError(f"{name} rejected this API key.") from None
        if any(w in lowered for w in ("404", "not found", "does not exist")):
            raise AIKeyError(f"{name} has no model called {model} for this key.") from None
        if "429" in lowered or "quota" in lowered or "rate" in lowered:
            raise AIKeyError(f"{name} says this key is out of quota or rate-limited right now.") from None
        raise AIKeyError(f"{name} could not run {model}: {text[:200]}") from None