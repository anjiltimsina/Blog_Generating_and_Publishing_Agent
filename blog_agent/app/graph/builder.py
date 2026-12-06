from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app.core.config import settings
from app.graph.nodes.images import generate_images
from app.graph.nodes.planning import approve_sub_topics, plan_research
from app.graph.nodes.reference import process_references
from app.graph.nodes.research import fan_out_research, research_worker
from app.graph.nodes.review import (
    apply_prompt_edit,
    apply_selection_edit,
    auto_revise,
    complete_run,
    evaluate_blog,
    human_review,
    route_after_evaluation,
    route_after_human,
)
from app.graph.nodes.output import (
    choose_output,
    export_files,
    prepare_publish_meta,
    publish_to_platforms,
)
from app.graph.nodes.sources import number_sources
from app.graph.nodes.writing import generate_blog
from app.graph.state import BlogState


def build_graph(checkpointer=None):
    g = StateGraph(BlogState)

    g.add_node("process_references", process_references)
    g.add_node("plan_research", plan_research)
    g.add_node("approve_sub_topics", approve_sub_topics)
    g.add_node("research_worker", research_worker)
    g.add_node("number_sources", number_sources)
    g.add_node("generate_blog", generate_blog)
    g.add_node("evaluate_blog", evaluate_blog)
    g.add_node("auto_revise", auto_revise)
    g.add_node("human_review", human_review)
    g.add_node("apply_selection_edit", apply_selection_edit)
    g.add_node("apply_prompt_edit", apply_prompt_edit)
    g.add_node("generate_images", generate_images)
    g.add_node("complete_run", complete_run)
    g.add_node("prepare_publish_meta", prepare_publish_meta)
    g.add_node("choose_output", choose_output)
    g.add_node("export_files", export_files)
    g.add_node("publish_to_platforms", publish_to_platforms)

    # research
    g.add_edge(START, "process_references")
    g.add_edge("process_references", "plan_research")
    g.add_edge("plan_research", "approve_sub_topics")
    g.add_conditional_edges("approve_sub_topics", fan_out_research, ["research_worker"])
    g.add_edge("research_worker", "number_sources")

    # writing + automatic review
    g.add_edge("number_sources", "generate_blog")
    g.add_edge("generate_blog", "evaluate_blog")
    g.add_conditional_edges("evaluate_blog", route_after_evaluation, ["human_review", "auto_revise"])
    g.add_edge("auto_revise", "evaluate_blog")

    # human review
    g.add_conditional_edges(
        "human_review",
        route_after_human,
        ["generate_images", "apply_selection_edit", "apply_prompt_edit", "human_review"],
    )
    g.add_edge("apply_selection_edit", "human_review")
    g.add_edge("apply_prompt_edit", "human_review")

    # after approval
    g.add_edge("generate_images", "prepare_publish_meta")
    g.add_edge("prepare_publish_meta", "choose_output")
    g.add_edge("choose_output", "export_files")
    g.add_edge("export_files", "publish_to_platforms")
    g.add_edge("publish_to_platforms", "complete_run")
    g.add_edge("complete_run", END)  # publishing plugs in here (Part 7)

    return g.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver())


def run_config(thread_id: str) -> dict:
    """Per-run config: thread id (for pause/resume) + a cap on parallel workers."""
    return {
        "configurable": {"thread_id": thread_id},
        "max_concurrency": settings.max_parallel_workers,
    }