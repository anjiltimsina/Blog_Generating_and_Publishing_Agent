from app.core.config import settings
from app.graph.state import BlogState
from app.schemas.blog import Source
from app.services.reference import extract_url_text
from app.services.url_guard import is_public_http_url

def process_references(state: BlogState) -> dict:
    parts = [state["reference_text"]] if state.get("reference_text") else []
    warnings: list[str] = []
    sources: list[dict] = []
    

    for url in state.get("reference_urls", []):
        if not is_public_http_url(url):
            warnings.append(f"Skipped a reference URL that is not a public web address: {url}")
            continue
        text = extract_url_text(url)
        if text:
            parts.append(f"### Source: {url}\n{text}")
            sources.append(Source(url=url).model_dump())
        else:
            warnings.append(f"Could not read reference URL: {url}")

    combined = "\n\n".join(parts)[: settings.max_reference_total_chars]
    return {"reference_text": combined, "warnings": warnings, "sources": sources}