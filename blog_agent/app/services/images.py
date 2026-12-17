"""Pictures for blogs, drawn with the user's own image model (Google Gemini or OpenAI).
Writing models such as Claude or Cerebras can't draw, so images are a separate, optional
setting. Every call here sends the key in a header, never in the URL."""
import base64
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.llm.context import ImageConfig

GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"
OPENAI_API = "https://api.openai.com/v1"
IMAGE_PROVIDERS = {"gemini": "Google Gemini", "openai": "OpenAI"}
TEST_PROMPT = "A small green leaf on a plain white background, simple flat illustration."


class ImageError(Exception):
    """A problem that is safe to show the user (never contains the key)."""


@dataclass
class Picture:
    data: bytes
    mime: str


def _is_openai_image_model(name: str) -> bool:
    return name.startswith(("gpt-image", "dall-e", "chatgpt-image"))


def _is_gemini_image_model(name: str) -> bool:
    # Imagen left the Gemini API in August 2026; the "-image" models draw now
    return ("image" in name or "nano-banana" in name) and "imagen" not in name


def _fail(response: httpx.Response, name: str) -> None:
    if response.status_code in (400, 401, 403) and "key" in response.text.lower():
        raise ImageError(f"{name} rejected this API key.")
    if response.status_code in (401, 403):
        raise ImageError(f"{name} rejected this API key, or it can't use this model.")
    if response.status_code == 404:
        raise ImageError(f"{name} has no such image model for this key.")
    if response.status_code == 429:
        raise ImageError(f"{name} says this key is out of quota or rate-limited right now.")
    if response.status_code == 400:
        raise ImageError(f"{name} refused the request. This model may not make images.")
    raise ImageError(f"{name} answered with status {response.status_code}.")


def list_image_models(provider: str, api_key: str) -> list[str]:
    name = IMAGE_PROVIDERS.get(provider)
    if name is None:
        raise ImageError("Only Google Gemini and OpenAI can make images.")
    try:
        if provider == "gemini":
            response = httpx.get(f"{GEMINI_API}/models", headers={"x-goog-api-key": api_key},
                                 params={"pageSize": 1000}, timeout=20)
        else:
            response = httpx.get(f"{OPENAI_API}/models", headers={"Authorization": f"Bearer {api_key}"}, timeout=20)
    except httpx.HTTPError:
        raise ImageError(f"Could not reach {name}. Try again in a moment.") from None
    if response.status_code != 200:
        _fail(response, name)
    data = response.json()
    if provider == "gemini":
        names = [m["name"].removeprefix("models/") for m in data.get("models", [])]
        return sorted({n for n in names if _is_gemini_image_model(n)}, reverse=True)
    return sorted({m["id"] for m in data.get("data", []) if _is_openai_image_model(m["id"])}, reverse=True)


def _openai(config: ImageConfig, prompt: str) -> Picture:
    body = {"model": config.model, "prompt": prompt, "n": 1, "size": settings.image_size}
    if config.model.startswith(("gpt-image", "chatgpt-image")):
        body["quality"] = "medium"  # the cost estimate assumes medium quality
    response = httpx.post(f"{OPENAI_API}/images/generations", json=body,
                          headers={"Authorization": f"Bearer {config.api_key}"}, timeout=180)
    if response.status_code != 200:
        _fail(response, "OpenAI")
    item = response.json()["data"][0]
    if item.get("b64_json"):
        return Picture(base64.b64decode(item["b64_json"]), "image/png")
    download = httpx.get(item["url"], timeout=60)
    download.raise_for_status()
    return Picture(download.content, download.headers.get("content-type", "image/png"))


def _gemini(config: ImageConfig, prompt: str) -> Picture:
    response = httpx.post(
        f"{GEMINI_API}/models/{config.model}:generateContent",
        headers={"x-goog-api-key": config.api_key},
        json={
            "contents": [{"parts": [{"text": f"Draw this image for a blog post: {prompt}"}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
        },
        timeout=180,
    )
    if response.status_code != 200:
        _fail(response, "Google Gemini")
    for candidate in response.json().get("candidates", []):
        for part in (candidate.get("content") or {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                return Picture(base64.b64decode(inline["data"]), mime)
    raise ImageError("Google Gemini answered without an image. This model may not make images.")


def generate_image(config: ImageConfig, prompt: str) -> Picture:
    try:
        if config.provider == "openai":
            return _openai(config, prompt)
        if config.provider == "gemini":
            return _gemini(config, prompt)
    except httpx.HTTPError:
        raise ImageError("Could not reach the image provider. Try again in a moment.") from None
    raise ImageError("Only Google Gemini and OpenAI can make images.")


def check_image_model(config: ImageConfig) -> None:
    """Draw one small test picture, so a key or model that can't make images is caught now."""
    picture = generate_image(config, TEST_PROMPT)
    if not picture.data:
        raise ImageError("The provider sent back an empty image.")