import logging
import time
from langchain_core.runnables import RunnableConfig
from langgraph.types import Send

from app.core.config import settings
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_llm, get_structured_llm
from app.prompts.research import (
    EVALUATE_PROMPT,
    GLOBAL_KEYWORD_LINE,
    TOPIC_KEYWORD_LINE,
    QUERY_PROMPT,
    REFINE_PROMPT,
    RETRY_HINT,
)
from app.schemas.blog import ResearchResult, SearchQuery, Source, Verdict
from app.services.progress import report, run_id_of
from app.services.search import search_web

log = logging.getLogger(__name__)


def _write_query(topic: str, sub_topic: dict, global_keywords: list[str], hint: str) -> str:
    lines = []
    if global_keywords:
        lines.append(GLOBAL_KEYWORD_LINE.format(keywords=", ".join(global_keywords)))
    if sub_topic.get("keywords"):
        lines.append(TOPIC_KEYWORD_LINE.format(keywords=", ".join(sub_topic["keywords"])))
    prompt = QUERY_PROMPT.format(
        topic=topic,
        title=sub_topic["title"],
        description=sub_topic["description"],
        keyword_line="\n".join(lines),
        retry_hint=hint,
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


def _call(step: str, sub_topic: dict, fn, *args):
    """Run one external call, retrying briefly on errors (rate limits, timeouts,
    a malformed structured answer). Re-raises after the last try."""
    tries = settings.research_call_retries + 1
    for i in range(1, tries + 1):
        try:
            return fn(*args)
        except Exception as exc:
            if i == tries:
                raise
            log.warning(
                "Research step '%s' failed for sub-topic %s (try %d/%d): %s: %s",
                step, sub_topic["id"], i, tries, type(exc).__name__, exc,
            )
            time.sleep(settings.research_retry_wait_seconds * i)

def _quiet(kind: str, **data) -> None:
    """Default progress callback: report nothing."""


def research_sub_topic(
    topic: str,
    sub_topic: dict,
    depth: str = "medium",
    user_keywords: list[str] | None = None,
    on_event=_quiet,
) -> dict:
    """Research one sub-topic. Retries with a new query until the quality bar is met;
    after max attempts, returns the best attempt (never raises for low quality).
    A failed attempt never throws away an earlier good one. Raises only if every
    attempt failed."""
    keywords = user_keywords or []
    best: dict | None = None
    queries: list[str] = []
    hint = ""
    last_error: Exception | None = None

    for attempt in range(1, settings.max_research_loops + 1):
        step = "write_query"
        try:
            query = _call(step, sub_topic, _write_query, topic, sub_topic, keywords, hint)
            queries.append(query)
            on_event("query", query=query, attempt=attempt) 

            step = "search"
            results = _call(step, sub_topic, search_web, query, depth)
            on_event("sources", count=len(results))
            if results:
                step = "refine"
                notes = _call(step, sub_topic, _refine, sub_topic, results)
                step = "evaluate"
                verdict = _call(step, sub_topic, _evaluate, sub_topic, notes)
            else:
                notes, verdict = "", Verdict(score=0.0, feedback="The search returned no results.")
        except Exception as exc:
            last_error = exc
            log.exception(
                "Research attempt %d failed at step '%s' for sub-topic %s",
                attempt, step, sub_topic["id"],
            )
            continue  # keep the best result so far and try a fresh attempt

        on_event("scored", score=verdict.score)                      # ← add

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

    if best is None:
        raise RuntimeError(f"All {attempt} research attempts failed") from last_error

    best["attempts"] = attempt
    best["queries"] = queries
    return best

def fan_out_research(state: BlogState) -> list[Send]:
    """One parallel worker per approved sub-topic."""
    return [
        Send(
            "research_worker",
            {
                "topic": state["topic"],
                "sub_topic": sub_topic,
                "depth": state.get("research_depth", "medium"),
                "keywords": state.get("search_keywords", []),
            },
        )
        for sub_topic in state["sub_topics"]
    ]


def research_worker(payload: dict, config: RunnableConfig | None = None) -> dict:
    """Graph node: runs one sub-topic. Never crashes the whole run."""
    sub_topic = payload["sub_topic"]
    run_id = run_id_of(config)

    def on_event(kind: str, **data) -> None:
        report(run_id, kind, sub_topic["id"], **data)

    try:
        result = research_sub_topic(
            payload["topic"], sub_topic, payload["depth"], payload["keywords"], on_event
        )
        on_event("done", score=result["quality_score"])
    except Exception:
        on_event("failed")
        log.exception("Research failed for sub-topic %s", sub_topic["id"])
        failed = ResearchResult(sub_topic_id=sub_topic["id"]).model_dump()
        return {
            "research_results": {sub_topic["id"]: failed},
            "warnings": [f"Research failed for '{sub_topic['title']}'."],
        }

    update: dict = {"research_results": {sub_topic["id"]: result}}
    if result["quality_score"] < settings.research_quality_threshold:
        update["warnings"] = [
            f"Research for '{sub_topic['title']}' stayed below the quality bar "
            f"(score {result['quality_score']:.2f} after {result['attempts']} attempts)."
        ]
    return update