from app.core.config import settings
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_llm
from app.llm.context import current_images
from app.prompts.writer import IMAGE_RULES, IMAGE_SLOT_FORMAT, NO_IMAGES_RULE, WRITER_PROMPT
from app.services.blog_format import  build_draft
from langchain_core.runnables import RunnableConfig
from app.services.blog_format import build_draft
from app.services.progress import report, run_id_of


def _image_rule(density: str) -> str:
    """No image model (or "none" chosen): the blog is text only, with no picture slots."""
    if density not in IMAGE_RULES or current_images() is None:
        return NO_IMAGES_RULE
    return IMAGE_SLOT_FORMAT.format(rule=IMAGE_RULES[density])

def _label_reference_text(reference_text: str, sources: list[dict]) -> str:
    """Give the user's reference URLs their source numbers so the writer can cite them."""
    for i, src in enumerate(sources, start=1):
        reference_text = reference_text.replace(
            f"### Source: {src['url']}", f"### Source [{i}]: {src['url']}"
        )
    return reference_text


def generate_blog(state: BlogState, config: RunnableConfig | None = None) -> dict:
    report(run_id_of(config), "writing")
    sources = state.get("sources", [])
    results = state.get("research_results", {})

    sections, weak = [], []
    for i, topic in enumerate(state["sub_topics"], start=1):
        res = results.get(topic["id"], {})
        notes = res.get("content") or "(no research available)"
        sections.append(f"### Section {i}: {topic['title']}\nGoal: {topic['description']}\nNotes:\n{notes}")
        if not res.get("content") or res.get("quality_score", 0) < settings.research_quality_threshold:
            weak.append(topic["title"])

    weak_line = (
        "\nThe research for these sections is weak: " + "; ".join(weak) + ". "
        "Keep them general and hedged, with no specific figures or strong claims.\n"
        if weak
        else ""
    )
    title = state.get("title")
    prompt = WRITER_PROMPT.format(
        topic=state["topic"],
        title_line=f"Required title: {title}" if title else "",
        title_rule=" (use exactly the required title)" if title else " with a compelling title of at most 100 characters",
        sections="\n\n".join(sections),
        source_list="\n".join(f"[{i}] {s.get('title') or s['url']}" for i, s in enumerate(sources, 1))
        or "(none)",
        reference=_label_reference_text(state.get("reference_text", ""), sources) or "(none)",
        weak_line=weak_line,
        image_rule=_image_rule(state.get("image_density", "medium")),    )

    draft = get_llm(ModelRole.strong).invoke(prompt).text
    return build_draft(draft, sources)