from app.core.config import settings
from app.graph.state import BlogState
from app.schemas.blog import Source
from app.services.reference import extract_url_text


def process_references(state: BlogState) -> dict:
    """Turn reference URLs into one text block + a source list.
    Unreadable URLs become warnings, not errors."""
    parts = [state["reference_text"]] if state.get("reference_text") else []
    warnings = list(state.get("warnings", []))
    sources: list[Source] = []

    for url in state.get("reference_urls", []):
        text = extract_url_text(url)
        if text:
            parts.append(f"### Source: {url}\n{text}")
            sources.append(Source(url=url).model_dump())
        else:
            warnings.append(f"Could not read reference URL: {url}")

    combined = "\n\n".join(parts)[: settings.max_reference_total_chars]
    return {"reference_text": combined, "warnings": warnings, "sources": sources}