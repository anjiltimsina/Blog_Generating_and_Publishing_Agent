import base64

import httpx

from app.core.config import settings


def images_enabled() -> bool:
    return bool(settings.image_api_key and settings.image_model)


def generate_image(description: str) -> bytes:
    """Provider-specific code lives only here (OpenAI-compatible API)."""
    response = httpx.post(
        f"{settings.image_base_url}/images/generations",
        headers={"Authorization": f"Bearer {settings.image_api_key}"},
        json={
            "model": settings.image_model,
            "prompt": description,
            "size": settings.image_size,
            "n": 1,
        },
        timeout=120,
    )
    response.raise_for_status()
    item = response.json()["data"][0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    return httpx.get(item["url"], timeout=60).content