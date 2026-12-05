import html
import re
from urllib.parse import urlparse
import markdown

_CITATION = re.compile(r"[\[【]\s*(\d+(?:\s*[,，]\s*\d+)*)\s*[\]】]")
_ASCII_CITATION = re.compile(r"\[(\d+)\]")
IMAGE_SLOT = re.compile(r"\[\[IMAGE:\s*(.+?)\]\]")


def _numbers(group: str) -> list[int]:
    return [int(n) for n in re.split(r"\s*[,，]\s*", group)]


def normalize_citations(text: str, source_count: int) -> str:
    """Unify citation styles to [n][m] and drop numbers that don't exist. Numbers are kept."""

    def swap(match: re.Match) -> str:
        return "".join(f"[{n}]" for n in _numbers(match.group(1)) if 1 <= n <= source_count)

    return _CITATION.sub(swap, text)


def _renumber(text: str, sources: list[dict]) -> tuple[str, list[int]]:
    """Renumber by first appearance. Returns the new text and the old numbers in new order."""
    order: dict[int, int] = {}

    def swap(match: re.Match) -> str:
        pieces = []
        for old in _numbers(match.group(1)):
            if not 1 <= old <= len(sources):
                continue
            if old not in order:
                order[old] = len(order) + 1
            pieces.append(f"[{order[old]}]")
        return "".join(pieces)

    return _CITATION.sub(swap, text), list(order)



def _label(src: dict) -> str:
    """Title if there is a real one, otherwise the site name."""
    title = (src.get("title") or "").strip()
    if not title or title.startswith(("http://", "https://")):
        return urlparse(src["url"]).netloc.removeprefix("www.") or src["url"]
    return title


def renumber_citations(text: str, sources: list[dict]) -> tuple[str, list[dict]]:
    body, olds = _renumber(text, sources)
    return body, [sources[o - 1] for o in olds]


def build_references(cited: list[dict]) -> str:
    if not cited:
        return ""
    lines = []
    for i, src in enumerate(cited, start=1):
        title = _label(src).replace("[", "(").replace("]", ")")
        lines.append(f"{i}. [{title}]({src['url']})")
    return "\n\n## References\n\n" + "\n".join(lines) + "\n"


def to_html(markdown_text: str) -> str:
    """Image slots become visible placeholders; the rest is standard Markdown."""
    with_slots = IMAGE_SLOT.sub(
        lambda m: f'\n\n<div class="image-placeholder">Image: {html.escape(m.group(1))}</div>\n\n',
        markdown_text,
    )
    return markdown.markdown(with_slots, extensions=["extra", "sane_lists"])


def build_draft(body: str, sources: list[dict]) -> dict:
    """body (original source numbers) -> everything the state stores about the draft."""
    body = normalize_citations(body, len(sources))
    numbered, olds = _renumber(body, sources)
    markdown_text = numbered.rstrip() + build_references([sources[o - 1] for o in olds])
    return {
        "draft_body": body,
        "draft_markdown": markdown_text,
        "draft_html": to_html(markdown_text),
        "cited_numbers": olds,  # display number n -> original number cited_numbers[n-1]
    }


def to_global_numbers(text: str, cited_numbers: list[int]) -> str:
    """Selected text from the review view uses display numbers; map back to the body's numbers."""

    def swap(match: re.Match) -> str:
        n = int(match.group(1))
        return f"[{cited_numbers[n - 1]}]" if 1 <= n <= len(cited_numbers) else match.group(0)

    return _ASCII_CITATION.sub(swap, text)


def find_passage(body: str, passage: str) -> tuple[int, int] | None:
    """Exact match first, then a whitespace-tolerant match. None if not found."""
    passage = passage.strip()
    if not passage:
        return None
    start = body.find(passage)
    if start != -1:
        return start, start + len(passage)
    pattern = r"\s+".join(re.escape(token) for token in passage.split())
    match = re.search(pattern, body)
    return (match.start(), match.end()) if match else None

_H1 = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_LOCAL_IMAGE = re.compile(r"!\[[^\]]*\]\(images/[^)]+\)")

PAGE_STYLE = (
    "body{max-width:720px;margin:2rem auto;padding:0 1rem;font-family:sans-serif;line-height:1.6}"
    ".image-placeholder{border:2px dashed #999;padding:1rem;color:#666;margin:1rem 0}"
)


def extract_title(markdown_text: str, fallback: str = "Untitled") -> str:
    match = _H1.search(markdown_text)
    return match.group(1) if match else fallback


def slugify(text: str, max_len: int = 60) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "blog"


def prepare_for_publishing(markdown_text: str) -> tuple[str, bool]:
    """Platforms have their own title field and can't see local files.
    Returns the cleaned Markdown and whether local images had to be left out."""
    cleaned = _H1.sub("", markdown_text, count=1)
    cleaned = IMAGE_SLOT.sub("", cleaned)
    had_local_images = bool(_LOCAL_IMAGE.search(cleaned))
    cleaned = _LOCAL_IMAGE.sub("", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip() + "\n"
    return cleaned, had_local_images


def build_html_page(title: str, description: str, body_html: str) -> str:
    """A complete, standalone HTML file for download."""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)}</title>"
        f'<meta name="description" content="{html.escape(description, quote=True)}">'
        f"<style>{PAGE_STYLE}</style></head><body>{body_html}</body></html>"
    )