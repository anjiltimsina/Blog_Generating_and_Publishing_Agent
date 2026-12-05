from langgraph.types import Command
from app.graph.builder import build_graph
graph = build_graph()
config = {"configurable": {"thread_id": "demo-1"}}
result = graph.invoke(
    {
        "topic": "How solar energy is changing rural Nepal",
        "num_sections": 4,
        "reference_urls": [],
    },
    config,
)

print("PAUSED:", result["__interrupt__"][0].value)

final = graph.invoke(Command(resume={"approved": True}), config)
print("\ninterrupt still pending?", final.get("__interrupt__"))
print("APPROVED sub-topics:")
for t in final["sub_topics"]:
    print(f"- {t['id']}: {t['title']}")
print("status:", final["status"])