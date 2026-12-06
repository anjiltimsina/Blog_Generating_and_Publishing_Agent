import sys
import uuid

from langgraph.types import Command

from app.db.checkpointer import create_checkpointer
from app.graph.builder import build_graph, run_config


def main() -> None:
    mode = sys.argv[1]
    saver, pool = create_checkpointer()
    graph = build_graph(saver)
    try:
        if mode == "start":
            thread_id = str(uuid.uuid4())
            result = graph.invoke(
                {
                    "topic": "How solar energy is changing rural Nepal",
                    "num_sections": 3,
                    "reference_urls": [],
                    "search_keywords": ["Nepal solar"],
                    "research_depth": "low",
                    "image_density": "medium",
                },
                run_config(thread_id),
            )
            topics = result["__interrupt__"][0].value["sub_topics"]
            print("PAUSED. sub-topics:", [t["title"] for t in topics])
            print("\nNow close this terminal's Python completely, then run:")
            print(f"python -m scripts.try_persistence resume {thread_id}")
        else:
            thread_id = sys.argv[2]
            snapshot = graph.get_state(run_config(thread_id))
            print("RESTORED. topic:", snapshot.values.get("topic"), "| next node:", snapshot.next)
            result = graph.invoke(Command(resume={"approved": True}), run_config(thread_id))
            payload = result["__interrupt__"][0].value
            print("Continued and now paused at:", payload["type"], "| score:", payload["evaluator_score"])
    finally:
        pool.close()


main()