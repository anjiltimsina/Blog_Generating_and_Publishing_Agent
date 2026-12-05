from app.graph.nodes.research import research_sub_topic

sub = {
    "id": "t1",
    "title": "Solar Electrification of Households",
    "description": "How solar home systems and micro-grids increased electricity access in rural Nepal.",
}
r = research_sub_topic("How solar energy is changing rural Nepal", sub, depth="medium")

print("attempts:", r["attempts"], "| score:", r["quality_score"])
print("queries:", r["queries"])
print("sources:", [s["url"] for s in r["sources"]])
print("\n", r["content"][:1500])