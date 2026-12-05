from langgraph.types import Command

from app.graph.builder import build_graph, run_config

graph = build_graph()
config = run_config("demo-2")

graph.invoke(
    {
        "topic": "How solar energy is changing rural Nepal",
        "num_sections": 3,
        "reference_urls": [],
        "search_keywords": ["Nepal solar subsidy", "off-grid"],
        "research_depth": "low",
    },
    config,
)
final = graph.invoke(Command(resume={"approved": True}), config)

for t in final["sub_topics"]:
    r = final["research_results"][t["id"]]
    print(f"\n== {t['title']} | score {r['quality_score']} | attempts {r['attempts']}")
    print("queries:", r["queries"])
    print(r["content"][:500])

print("\nSOURCES:")
for i, s in enumerate(final["sources"], 1):
    print(f"[{i}] {s['url']}")
print("\nWARNINGS:", final.get("warnings", []))