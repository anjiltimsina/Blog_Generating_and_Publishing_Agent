from pathlib import Path

from langgraph.types import Command

from app.graph.builder import build_graph, run_config

graph = build_graph()
config = run_config("demo-4")


def review_payload(result):
    return result["__interrupt__"][0].value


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
result = graph.invoke(Command(resume={"approved": True}), config)  # approve sub-topics

p = review_payload(result)
print("score:", p["evaluator_score"], "| below bar:", p["below_quality_bar"])
print("issues:", p["evaluator_issues"])

# 1) edit one selected passage: the first normal paragraph
intro = next(x for x in p["markdown"].split("\n\n") if not x.startswith(("#", "[[")))
result = graph.invoke(
    Command(resume={"action": "edit_selection", "selected_text": intro, "comment": "Make this shorter and punchier."}),
    config,
)
p2 = review_payload(result)
print("\nnotice:", p2["notice"])
print("INTRO BEFORE:", intro)
print("INTRO AFTER :", next(x for x in p2["markdown"].split("\n\n") if not x.startswith(("#", "[["))))

# 2) free prompt for the whole blog
result = graph.invoke(
    Command(resume={"action": "edit_prompt", "comment": "End the conclusion with one call-to-action sentence."}),
    config,
)

# 3) approve
result = graph.invoke(Command(resume={"action": "approve"}), config)
print("\nstatus:", result["status"])

out = Path("output")
out.mkdir(exist_ok=True)
(out / "blog.md").write_text(result["draft_markdown"], encoding="utf-8")
print(result["draft_markdown"][-800:])