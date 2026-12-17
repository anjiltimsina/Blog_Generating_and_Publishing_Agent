import logging
from dataclasses import asdict
from pathlib import Path

from langgraph.types import interrupt

from app.core.config import settings
from app.db.session import SessionLocal
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_llm
from app.prompts.publish import DESCRIPTION_PROMPT
from app.services.blog_format import (
    build_html_page,
    extract_title,
    prepare_for_publishing,
    slugify,
    to_html,
)
from app.services.integrations import connected_platforms, get_credentials
from app.services.publishers import PUBLISHERS, Post, PublisherError

log = logging.getLogger(__name__)

def _connected(user_id: str | None) -> list[str]:
    if not user_id:
        return []
    with SessionLocal() as session:
        return [p for p in connected_platforms(session, user_id) if p in PUBLISHERS]


def _credentials(user_id: str | None, platform: str):
    if not user_id:
        return None
    with SessionLocal() as session:
        return get_credentials(session, user_id, platform)


def _trim(text: str, limit: int = 160) -> str:
    """Cut at a word boundary, never mid-word."""
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:- ") + "…"

def prepare_publish_meta(state: BlogState) -> dict:
    """Title comes from the blog's heading; the description is a short LLM call."""
    prompt = DESCRIPTION_PROMPT.format(body=state["draft_body"][:6000])
    description = get_llm(ModelRole.fast).invoke(prompt).text.strip().strip('"')
    return {
        "publish_title": extract_title(state["draft_markdown"]),
        "publish_description": _trim(description),
    }


def choose_output(state: BlogState) -> dict:
    """Pause: the user confirms title/description and picks platforms ([] = download only)."""
    decision = interrupt(
        {
            "type": "choose_output",
            "title": state["publish_title"],
            "description": state["publish_description"],
            "available_platforms": _connected(state.get("user_id")),
            "download_formats": ["md", "html"],
        }
    ) or {}
    return {
        "publish_title": decision.get("title") or state["publish_title"],
        "publish_description": decision.get("description") or state["publish_description"],
        "publish_platforms": decision.get("platforms", []),
        "publish_as_draft": decision.get("publish_as_draft", True),
    }


def export_files(state: BlogState) -> dict:
    """Always write the downloadable files."""
    out_dir = Path(settings.exports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(state["publish_title"])
    md_path, html_path = out_dir / f"{slug}.md", out_dir / f"{slug}.html"

    md_path.write_text(state["draft_markdown"], encoding="utf-8")
    html_path.write_text(
        build_html_page(state["publish_title"], state["publish_description"], state["draft_html"]),
        encoding="utf-8",
    )
    return {"exports": {"md": str(md_path), "html": str(html_path)}}


def publish_to_platforms(state: BlogState) -> dict:
    """Publish to each chosen platform. One platform failing never stops the others
    or the run: it becomes a warning."""
    platforms = state.get("publish_platforms", [])
    if not platforms:
        return {"published": [], "warnings": []}

    markdown_text, had_local_images = prepare_for_publishing(state["draft_markdown"])
    post = Post(state["publish_title"], state["publish_description"], markdown_text, to_html(markdown_text))
    draft = state.get("publish_as_draft", True)
    published: list[dict] = []
    warnings: list[str] = []
    if had_local_images:
        warnings.append("Some older pictures were saved on the server only, so they were left out.")

    for name in platforms:
        publisher = PUBLISHERS.get(name)
        creds = _credentials(state.get("user_id"), name) if publisher else None
        if creds is None:
            warnings.append(f"Platform '{name}' is not connected to your account.")
            continue
        try:
            published.append(asdict(publisher.publish(creds, post, draft)))
        except PublisherError as exc:
            warnings.append(f"Publishing to '{name}' failed: {exc}")
        except Exception:
            log.exception("Publishing to %s failed", name)
            warnings.append(f"Publishing to '{name}' failed.")

    return {"published": published, "warnings": warnings}