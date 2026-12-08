from typing import Annotated, TypedDict
import operator
from app.schemas.blog import (
    HumanFeedback,
    ImageDensity,
    ResearchResult,
    RunStatus,
    SubTopic,
    Source,
)

def merge_results(current: dict, new: dict) -> dict:
    """Parallel workers each return one entry keyed by sub-topic id.
    A retry simply overwrites its own entry."""
    return {**(current or {}), **new}


def merge_sources(current: list[dict], new: list[dict]) -> list[dict]:
    """Combine sources from all workers, de-duplicated by URL, order preserved."""
    merged = list(current or [])
    seen = {s["url"] for s in merged}
    for s in new:
        if s["url"] not in seen:
            merged.append(s)
            seen.add(s["url"])
    return merged


class BlogState(TypedDict, total=False):
    # Input
    topic: str
    title: str | None
    num_sections: int
    image_density: str
    reference_urls: list[str]
    reference_text: str  # extracted from URLs / uploaded PDFs

    # Research (plain dicts; shapes are defined by the Pydantic schemas)
    sub_topics: list[dict]
    research_results: Annotated[dict[str, dict], merge_results]
    sources: Annotated[list[dict], merge_sources]
    search_keywords: list[str]
    research_depth: str

    # Generation
    draft_markdown: str
    draft_html: str
    draft_body: str
    cited_numbers: list[int]

    # Review
    human_feedback: dict | None
    evaluator_score: float
    review_loop_count: int
    evaluator_issues: list[str]
    review_notice: str

    # Control
    status: str
    error: str | None
    warnings: Annotated[list[str], operator.add]

    # Output
    publish_title: str
    publish_description: str
    publish_platforms: list[str]
    publish_as_draft: bool
    user_id: str  # whose publishing accounts to use (credentials are never stored in state)
    exports: dict[str, str]
    published: list[dict]