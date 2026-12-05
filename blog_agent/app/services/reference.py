import io
import logging

import trafilatura
from pypdf import PdfReader
from tavily import TavilyClient
from app.core.config import settings

log = logging.getLogger(__name__)

def _extract_with_trafilatura(url: str) -> str | None:
    downloaded = trafilatura.fetch_url(url)
    return trafilatura.extract(downloaded) if downloaded else None

def _extract_with_tavily(url: str) -> str | None:
    if not settings.tavily_api_key:
        return None
    result = TavilyClient(api_key=settings.tavily_api_key).extract(urls=[url])
    items = result.get("results", [])
    return items[0].get("raw_content") if items else None

def extract_url_text(url: str) -> str | None:
    """Try the free extractor first, then Tavily. Returns None if both fail."""
    for extractor in (_extract_with_trafilatura, _extract_with_tavily):
        try:
            text = extractor(url)
        except Exception as e:
            log.warning("%s failed for %s: %s", extractor.__name__, url, e)
            continue
        if text and text.strip():
            return text.strip()[: settings.max_chars_per_reference]
    return None


def extract_pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text.strip()[: settings.max_chars_per_reference]