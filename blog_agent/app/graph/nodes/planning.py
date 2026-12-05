from langgraph.types import interrupt

from app.core.config import settings
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_structured_llm
from app.prompts.planner import PLANNER_PROMPT
from app.schemas.blog import RunStatus, SubTopic, SubTopicPlan

REFERENCE_CHARS_FOR_PLANNER = 6000


def _to_sub_topics(items: list[dict]) -> list[dict]:
    """Validate + assign ids in code (the LLM never invents ids)."""
    return [
            SubTopic(
            id=f"t{i}",
            title=t["title"],
            description=t.get("description", ""),
            keywords=t.get("keywords", []),
        ).model_dump()
        for i, t in enumerate(items, start=1)
    ]


def plan_research(state: BlogState) -> dict:
    """Planner model splits the topic into sub-topics (one per parallel worker)."""
    n = state.get("num_sections", settings.default_num_sections)
    title = state.get("title")
    prompt = PLANNER_PROMPT.format(
        topic=state["topic"],
        title_line=f"Blog title: {title}" if title else "",
        n=n,
        reference=state.get("reference_text", "")[:REFERENCE_CHARS_FOR_PLANNER] or "(none)",
    )
    plan = get_structured_llm(ModelRole.strong, SubTopicPlan).invoke(prompt)
    topics = _to_sub_topics([t.model_dump() for t in plan.topics[:n]])
    return {"sub_topics": topics, "status": RunStatus.waiting_for_approval.value}


def approve_sub_topics(state: BlogState) -> dict:
    """Pause until the user approves, or sends an edited list."""
    decision = interrupt({"type": "approve_sub_topics", "sub_topics": state["sub_topics"]})
    update: dict = {"status": RunStatus.running.value}
    edited = (decision or {}).get("sub_topics")
    if edited:
        update["sub_topics"] = _to_sub_topics(edited)
    return update