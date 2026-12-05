import sys

from langgraph.types import Command

from app.graph.builder import build_graph, run_config

platforms = sys.argv[1:]  # e.g. `python -m scripts.try_output devto`; none = download only

graph = build_graph()
config = run_config("demo-5")

graph.invoke(
    {
        "topic": "How solar energy is changing rural Nepal",
        "num_sections": 3,
        "reference_urls": [],
        "search_keywords": ["Nepal solar"],
        "research_depth": "low",
        "image_density": "medium",
    },
    config,
)
graph.invoke(Command(resume={"approved": True}), config)             # approve sub-topics
result = graph.invoke(Command(resume={"action": "approve"}), config)  # approve the text

p = result["__interrupt__"][0].value
print("title:", p["title"])
print("description:", p["description"])
print("configured platforms:", p["available_platforms"])

result = graph.invoke(Command(resume={"platforms": platforms}), config)
print("\nstatus:", result["status"])
print("exports:", result["exports"])
print("published:", result["published"])
print("warnings:", result.get("warnings", []))