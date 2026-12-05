from app.core.config import settings
from app.llm.factory import ModelRole, get_llm, get_structured_llm
from app.prompts.research import EVALUATE_PROMPT, QUERY_PROMPT, REFINE_PROMPT, RETRY_HINT
from app.schemas.blog import ResearchResult, SearchQuery, Source, Verdict
from app.services.search import search_web


def _write_query(topic: str, sub_topic: dict, hint: str) -> str:
    prompt = QUERY_PROMPT.format(
        topic=topic, title=sub_topic["title"], description=sub_topic["description"], retry_hint=hint
    )
    return get_structured_llm(ModelRole.fast, SearchQuery).invoke(prompt).query



def _refine(sub_topic: dict, results: list[dict]) -> str:
    numbered = "\n\n".join(
        f"[{i}] {r['title']} ({r['url']})\n{r['content']}" for i, r in enumerate(results, 1)
    )
    prompt = REFINE_PROMPT.format(
        title=sub_topic["title"], description=sub_topic["description"], results=numbered
    )
    return get_llm(ModelRole.fast).invoke(prompt).text

def _evaluate(sub_topic: dict, notes: str) -> Verdict:
    prompt = EVALUATE_PROMPT.format(
        title=sub_topic["title"], description=sub_topic["description"], notes=notes
    )
    return get_structured_llm(ModelRole.evaluator, Verdict).invoke(prompt)


def research_sub_topic(topic: str, sub_topic: dict, depth: str = "medium") -> dict:
    """Research one sub-topic. Retries with a new query until the quality bar is met;
    after max attempts, returns the best attempt (never raises for low quality)."""
    best: dict | None = None
    queries: list[str] = []
    hint = ""

    for attempt in range(1, settings.max_research_loops + 1):
        query = _write_query(topic, sub_topic, hint)
        queries.append(query)

        results = search_web(query, depth)
        if results:
            notes = _refine(sub_topic, results)
            verdict = _evaluate(sub_topic, notes)
        else:
            notes, verdict = "", Verdict(score=0.0, feedback="The search returned no results.")

        candidate = ResearchResult(
            sub_topic_id=sub_topic["id"],
            content=notes,
            sources=[Source(url=r["url"], title=r["title"]) for r in results],
            quality_score=verdict.score,
        ).model_dump()

        if best is None or candidate["quality_score"] > best["quality_score"]:
            best = candidate
        if verdict.score >= settings.research_quality_threshold:
            break
        hint = RETRY_HINT.format(query=query, feedback=verdict.feedback)

    best["attempts"] = attempt
    best["queries"] = queries
    return best