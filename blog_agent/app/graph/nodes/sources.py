import re

from app.graph.state import BlogState

_CITATION = re.compile(r"[\[【](\d+)[\]】]")


def number_sources(state: BlogState) -> dict:
    """Renumber each worker's local [n] citations into one global numbering.
    User reference URLs keep the first numbers; research sources follow in sub-topic order."""
    sources = list(state.get("sources", []))
    index = {s["url"]: i for i, s in enumerate(sources, start=1)}
    updated: dict[str, dict] = {}

    for sub_topic in state["sub_topics"]:
        result = state["research_results"].get(sub_topic["id"])
        if not result or result.get("numbered"):
            continue

        local_to_global: dict[int, int] = {}
        for local_n, src in enumerate(result["sources"], start=1):
            if src["url"] not in index:
                sources.append(src)
                index[src["url"]] = len(sources)
            local_to_global[local_n] = index[src["url"]]

        def swap(match: re.Match) -> str:
            n = int(match.group(1))
            return f"[{local_to_global.get(n, n)}]"

        updated[sub_topic["id"]] = {
            **result,
            "content": _CITATION.sub(swap, result["content"]),
            "numbered": True,
        }

    return {"research_results": updated, "sources": sources}