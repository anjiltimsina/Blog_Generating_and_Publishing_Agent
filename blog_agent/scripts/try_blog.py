from pathlib import Path

from langgraph.types import Command

from app.graph.builder import build_graph, run_config

PAGE_HEAD = (
    '<meta charset="utf-8"><style>'
    "body{max-width:720px;margin:2rem auto;font-family:sans-serif;line-height:1.6}"
    ".image-placeholder{border:2px dashed #999;padding:1rem;color:#666;margin:1rem 0}"
    "</style>"
)

graph = build_graph()
config = run_config("demo-3")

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
final = graph.invoke(Command(resume={"approved": True}), config)

out = Path("output")
out.mkdir(exist_ok=True)
(out / "blog.md").write_text(final["draft_markdown"], encoding="utf-8")
(out / "blog.html").write_text(PAGE_HEAD + final["draft_html"], encoding="utf-8")

print(final["draft_markdown"])
print("\nWARNINGS:", final.get("warnings", []))