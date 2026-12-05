from app.core.config import settings
from app.graph.nodes import images

STATE = {"draft_markdown": "# T\n\n[[IMAGE: a pump]]\n\ntext"}


def _enable(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "image_api_key", "k")
    monkeypatch.setattr(settings, "image_model", "m")
    monkeypatch.setattr(settings, "images_dir", str(tmp_path))


def test_disabled_without_key_keeps_placeholders(monkeypatch):
    monkeypatch.setattr(settings, "image_api_key", "")
    assert images.generate_images(STATE) == {}


def test_slot_is_replaced_by_a_saved_image(monkeypatch, tmp_path):
    _enable(monkeypatch, tmp_path)
    monkeypatch.setattr(images, "generate_image", lambda d: b"PNGDATA")
    out = images.generate_images(STATE)
    assert "[[IMAGE" not in out["draft_markdown"]
    assert "![a pump](images/" in out["draft_markdown"]
    assert len(list(tmp_path.glob("*.png"))) == 1


def test_failed_image_keeps_slot_and_warns(monkeypatch, tmp_path):
    _enable(monkeypatch, tmp_path)

    def boom(description):
        raise RuntimeError("provider down")

    monkeypatch.setattr(images, "generate_image", boom)
    out = images.generate_images(STATE)
    assert "[[IMAGE: a pump]]" in out["draft_markdown"]
    assert out["warnings"]