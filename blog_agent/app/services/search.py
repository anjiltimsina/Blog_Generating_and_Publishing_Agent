from tavily import TavilyClient

from app.core.config import settings

# depth -> (number of results, Tavily search_depth)
DEPTH_SETTINGS = {
    "low": (3, "basic"),
    "medium": (5, "basic"),
    "high": (8, "advanced"),
}

def search_web(query: str, depth: str = "medium") -> list[dict]:
    """Returns [{'title', 'url', 'content'}]."""
    max_results, search_depth = DEPTH_SETTINGS[depth]
    response = TavilyClient(api_key=settings.tavily_api_key).search(
        query=query, max_results=max_results, search_depth=search_depth
    )
    return [
        {"title": r.get("title", ""), "url": r["url"], "content": r.get("content", "")[:2000]}
        for r in response.get("results", [])
    ]
