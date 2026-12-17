"""Pictures: drawn with the user's own image model, stored in the database, served publicly."""
import base64

import httpx
import pytest

from app.graph.nodes import images
from app.llm.context import AIConfig, ImageConfig, use_ai
from app.services import images as image_service
from app.services.images import ImageError, Picture, list_image_models

STATE = {"draft_markdown": "# T\n\n[[IMAGE: a pump]]\n\ntext"}
WRITER = AIConfig("anthropic", "claude-sonnet-5-5", "k")
PAINTER = ImageConfig("openai", "gpt-image-1.5", "img-key")


def test_no_image_model_removes_the_slots():
    with use_ai(WRITER):
        out = images.generate_images(STATE)
    assert "[[IMAGE" not in out["draft_markdown"]
    assert "text" in out["draft_markdown"]


def test_slot_becomes_a_public_link(monkeypatch):
    saved = []
    monkeypatch.setattr(images, "generate_image", lambda cfg, d: Picture(b"PNGDATA", "image/png"))
    monkeypatch.setattr(images, "save_image", lambda sf, run_id, data, mime: saved.append(data) or "https://api.example/images/" + "a" * 32 + ".png")
    with use_ai(WRITER, PAINTER):
        out = images.generate_images(STATE)
    assert "![a pump](https://api.example/images/" in out["draft_markdown"]
    assert saved == [b"PNGDATA"]


def test_failed_image_keeps_slot_and_warns(monkeypatch):
    def boom(cfg, description):
        raise ImageError("OpenAI says this key is out of quota or rate-limited right now.")

    monkeypatch.setattr(images, "generate_image", boom)
    with use_ai(WRITER, PAINTER):
        out = images.generate_images(STATE)
    assert "[[IMAGE: a pump]]" in out["draft_markdown"]
    assert "quota" in out["warnings"][0]


def _response(status, payload, url="https://x"):
    return httpx.Response(status, json=payload, request=httpx.Request("GET", url))


def test_lists_only_image_models(monkeypatch):
    monkeypatch.setattr(image_service.httpx, "get", lambda *a, **k: _response(200, {"data": [
        {"id": "gpt-image-1.5"}, {"id": "gpt-5-mini"}, {"id": "dall-e-3"}, {"id": "whisper-1"}]}))
    assert list_image_models("openai", "k") == ["gpt-image-1.5", "dall-e-3"]

    monkeypatch.setattr(image_service.httpx, "get", lambda *a, **k: _response(200, {"models": [
        {"name": "models/gemini-3.6-flash"}, {"name": "models/gemini-nano-banana-2.1"},
        {"name": "models/gemini-3.1-flash-image-preview"}, {"name": "models/imagen-4.0-generate-001"}]}))
    assert list_image_models("gemini", "k") == ["gemini-nano-banana-2.1", "gemini-3.1-flash-image-preview"]

    with pytest.raises(ImageError, match="Only Google Gemini and OpenAI"):
        list_image_models("anthropic", "k")


def test_gemini_picture_is_read_from_the_reply(monkeypatch):
    png = base64.b64encode(b"GEMINIPNG").decode()
    seen = {}

    def post(url, headers=None, json=None, timeout=None):
        seen.update(url=url, headers=headers)
        return _response(200, {"candidates": [{"content": {"parts": [
            {"text": "here"}, {"inlineData": {"mimeType": "image/png", "data": png}}]}}]}, url)

    monkeypatch.setattr(image_service.httpx, "post", post)
    picture = image_service.generate_image(ImageConfig("gemini", "gemini-nano-banana-2.1", "gk"), "a pump")
    assert picture.data == b"GEMINIPNG"
    assert seen["headers"] == {"x-goog-api-key": "gk"} and "gk" not in seen["url"]


def test_openai_picture_and_errors(monkeypatch):
    png = base64.b64encode(b"OPENAIPNG").decode()
    monkeypatch.setattr(image_service.httpx, "post", lambda url, **k: _response(200, {"data": [{"b64_json": png}]}, url))
    assert image_service.generate_image(PAINTER, "a pump").data == b"OPENAIPNG"

    monkeypatch.setattr(image_service.httpx, "post", lambda url, **k: _response(401, {"error": {"message": "Incorrect API key"}}, url))
    with pytest.raises(ImageError, match="rejected"):
        image_service.generate_image(PAINTER, "a pump")