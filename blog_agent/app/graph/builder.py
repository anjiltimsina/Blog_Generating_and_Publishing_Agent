from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from app.graph.nodes.planning import approve_sub_topics, plan_research
from app.graph.nodes.reference import process_references
from app.graph.state import BlogState


def build_graph(checkpointer=None):
    g = StateGraph(BlogState)

    g.add_node("process_references", process_references)
    g.add_node("plan_research", plan_research)
    g.add_node("approve_sub_topics", approve_sub_topics)

    g.add_edge(START, "process_references")
    g.add_edge("process_references", "plan_research")
    g.add_edge("plan_research", "approve_sub_topics")
    g.add_edge("approve_sub_topics", END)  # research workers plug in here (Part 4b)

    return g.compile(checkpointer=checkpointer or InMemorySaver())


