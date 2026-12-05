from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app.core.config import settings
from app.graph.nodes.planning import approve_sub_topics, plan_research
from app.graph.nodes.reference import process_references
from app.graph.nodes.research import fan_out_research, research_worker
from app.graph.nodes.sources import number_sources
from app.graph.state import BlogState


def build_graph(checkpointer=None):
    g = StateGraph(BlogState)

    g.add_node("process_references", process_references)
    g.add_node("plan_research", plan_research)
    g.add_node("approve_sub_topics", approve_sub_topics)
    g.add_node("research_worker", research_worker)
    g.add_node("number_sources", number_sources)

    g.add_edge(START, "process_references")
    g.add_edge("process_references", "plan_research")
    g.add_edge("plan_research", "approve_sub_topics")
    g.add_conditional_edges("approve_sub_topics", fan_out_research, ["research_worker"])
    g.add_edge("research_worker", "number_sources")
    g.add_edge("number_sources", END)  # blog generation plugs in here (Part 5)

    return g.compile(checkpointer=checkpointer or InMemorySaver())


def run_config(thread_id: str) -> dict:
    """Per-run config: thread id (for pause/resume) + a cap on parallel workers."""
    return {
        "configurable": {"thread_id": thread_id},
        "max_concurrency": settings.max_parallel_workers,
    }