import logging
import uuid
from pathlib import Path

from app.core.config import settings
from app.graph.state import BlogState
from app.services.blog_format import IMAGE_SLOT, to_html
from app.services.images import generate_image, images_enabled

log = logging.getLogger(__name__)


def generate_images(state: BlogState) -> dict:
    """Fill each [[IMAGE: ...]] slot with a generated image. Does nothing until an
    image key is configured; a failed image leaves its slot in place and adds a warning."""
    if not images_enabled():
        return {}

    out_dir = Path(settings.images_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    def fill(match) -> str:
        description = match.group(1).strip()
        try:
            data = generate_image(description)
        except Exception:
            log.exception("Image generation failed: %s", description)
            warnings.append(f"Image generation failed for: {description}")
            return match.group(0)  # keep the slot
        name = f"{uuid.uuid4().hex[:12]}.png"
        (out_dir / name).write_bytes(data)
        alt = description.replace("[", "(").replace("]", ")")
        return f"![{alt}](images/{name})"

    markdown_text = IMAGE_SLOT.sub(fill, state["draft_markdown"])
    return {
        "draft_markdown": markdown_text,
        "draft_html": to_html(markdown_text),
        "warnings": warnings,
    }