import logging

from langchain_core.runnables import RunnableConfig

from app.graph.state import BlogState
from app.llm.context import current_images
from app.services.blog_format import IMAGE_SLOT, to_html
from app.services.image_store import save_image
from app.services.images import ImageError, generate_image
from app.services.progress import report, run_id_of

log = logging.getLogger(__name__)


def generate_images(state: BlogState, config: RunnableConfig | None = None) -> dict:
    """Fill each [[IMAGE: ...]] slot with a picture from the user's own image model, saved
    in the database behind a public link. Without an image model the slots are removed,
    so a text-only blog has no leftover placeholders. A failed picture keeps its slot
    (it is left out when publishing) and adds a warning."""
    markdown_text = state["draft_markdown"]
    if not IMAGE_SLOT.search(markdown_text):
        return {}

    images = current_images()
    if images is None:
        cleaned = IMAGE_SLOT.sub("", markdown_text)
        return {"draft_markdown": cleaned, "draft_html": to_html(cleaned)}

    from app.api.runtime import runtime  # imported here: the runtime imports the graph

    run_id = run_id_of(config)
    warnings: list[str] = []

    def fill(match) -> str:
        description = match.group(1).strip()
        try:
            picture = generate_image(images, description)
            url = save_image(runtime.session_factory, run_id, picture.data, picture.mime)
        except ImageError as exc:
            warnings.append(f"Image failed for “{description}”: {exc}")
            return match.group(0)  # keep the slot
        except Exception:
            log.exception("Image generation failed: %s", description)
            warnings.append(f"Image failed for “{description}”.")
            return match.group(0)
        report(run_id, "usage", stage="images", provider=images.provider, model=images.model,
               input=0, output=0, images=1)
        alt = description.replace("[", "(").replace("]", ")")
        return f"![{alt}]({url})"

    markdown_text = IMAGE_SLOT.sub(fill, markdown_text)
    return {"draft_markdown": markdown_text, "draft_html": to_html(markdown_text), "warnings": warnings}