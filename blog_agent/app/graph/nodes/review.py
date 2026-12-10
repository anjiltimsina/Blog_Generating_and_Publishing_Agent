import re

from langgraph.types import interrupt

from app.core.config import settings
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_llm, get_structured_llm
from app.prompts.review import EVALUATE_BLOG_PROMPT, REVISE_FULL_PROMPT, REVISE_SELECTION_PROMPT
from app.schemas.blog import BlogVerdict, RunStatus
from app.services.blog_format import build_draft, find_passage, to_global_numbers


import re

from langgraph.types import interrupt

from app.core.config import settings
from app.graph.state import BlogState
from app.llm.factory import ModelRole, get_llm, get_structured_llm
from app.prompts.review import EVALUATE_BLOG_PROMPT, REVISE_FULL_PROMPT, REVISE_SELECTION_PROMPT
from app.schemas.blog import BlogVerdict, RunStatus
from app.services.blog_format import build_draft, find_passage, to_global_numbers


# ---------- helpers ----------

def _notes(state: BlogState) -> str:
    results = state.get("research_results", {})
    return "\n\n".join(
        f"## {t['title']}\n{results.get(t['id'], {}).get('content') or '(no research)'}"
        for t in state["sub_topics"]
    )


def _source_list(sources: list[dict]) -> str:
    return "\n".join(f"[{i}] {s.get('title') or s['url']}" for i, s in enumerate(sources, 1)) or "(none)"


def _strip_fences(text: str) -> str:
    match = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```$", text.strip(), re.DOTALL)
    return (match.group(1) if match else text).strip()


# ---------- LLM calls (small, so tests can replace them) ----------

def _evaluate(state: BlogState) -> BlogVerdict:
    prompt = EVALUATE_BLOG_PROMPT.format(body=state["draft_body"], notes=_notes(state))
    return get_structured_llm(ModelRole.evaluator, BlogVerdict).invoke(prompt)


def _rewrite_full(state: BlogState, instruction: str) -> str:
    prompt = REVISE_FULL_PROMPT.format(
        body=state["draft_body"],
        instruction=instruction,
        notes=_notes(state),
        source_list=_source_list(state.get("sources", [])),
    )
    return _strip_fences(get_llm(ModelRole.strong).invoke(prompt).text)


def _rewrite_selection(state: BlogState, passage: str, comment: str) -> str:
    prompt = REVISE_SELECTION_PROMPT.format(
        body=state["draft_body"],
        passage=passage,
        comment=comment,
        notes=_notes(state),
        source_list=_source_list(state.get("sources", [])),
    )
    return _strip_fences(get_llm(ModelRole.strong).invoke(prompt).text)


# ---------- automatic review loop ----------

def evaluate_blog(state: BlogState) -> dict:
    verdict = _evaluate(state)
    return {"evaluator_score": verdict.score, "evaluator_issues": verdict.issues}


def route_after_evaluation(state: BlogState) -> str:
    if state["evaluator_score"] >= settings.final_quality_threshold:
        return "human_review"
    if state.get("review_loop_count", 0) < settings.max_review_loops:
        return "auto_revise"
    return "human_review"  # out of loops: let the human decide, with the score shown


def auto_revise(state: BlogState) -> dict:
    issues = state.get("evaluator_issues") or ["Improve the overall quality."]
    instruction = "A reviewer found these problems; fix them:\n- " + "\n- ".join(issues)
    update = build_draft(_rewrite_full(state, instruction), state.get("sources", []))
    update["review_loop_count"] = state.get("review_loop_count", 0) + 1
    return update


# ---------- human review loop ----------

def human_review(state: BlogState) -> dict:
    """Pause until the user decides. Resume with a ReviewDecision as a dict."""
    score = state.get("evaluator_score", 1.0)
    decision = interrupt(
        {
            "type": "review_blog",
            "markdown": state["draft_markdown"],
            "html": state["draft_html"],
            "evaluator_score": score,
            "evaluator_issues": state.get("evaluator_issues", []),
            "below_quality_bar": score < settings.final_quality_threshold,
            "notice": state.get("review_notice", ""),
        }
    )
    return {"human_feedback": decision or {}, "review_notice": ""}


def route_after_human(state: BlogState) -> str:
    action = (state.get("human_feedback") or {}).get("action")
    return {
        "approve": "generate_images",
        "edit_selection": "apply_selection_edit",
        "comments": "apply_selection_edit",
        "edit_prompt": "apply_prompt_edit",
    }.get(action, "human_review")  # unknown action: ask again


def apply_selection_edit(state: BlogState) -> dict:
    """Rewrite only the commented passages, one after another; the rest of the blog stays
    byte-for-byte the same. Handles one selection (edit_selection) or several (comments)."""
    feedback = state["human_feedback"]
    items = feedback.get("comments") or [
        {"selected_text": feedback.get("selected_text") or "", "comment": feedback.get("comment", "")}
    ]
    body = state["draft_body"]
    missing: list[str] = []
    for item in items:
        # every selection was made on the same displayed draft, so one number mapping fits all
        passage = to_global_numbers(item["selected_text"], state.get("cited_numbers", []))
        span = find_passage(body, passage)
        if span is None:
            missing.append(item["selected_text"])
            continue
        start, end = span
        replacement = _rewrite_selection({**state, "draft_body": body}, body[start:end], item["comment"])
        body = body[:start] + replacement + body[end:]

    if len(missing) == len(items):
        return {"review_notice": "Could not find the selected text in the draft. Select it again and retry."}
    update = build_draft(body, state.get("sources", []))
    if missing:
        quoted = "; ".join(f'"{m[:60]}"' for m in missing)
        update["review_notice"] = f"Applied {len(items) - len(missing)} comment(s); could not find: {quoted}"
    return update

def apply_prompt_edit(state: BlogState) -> dict:
    """A free-form instruction applies to the whole blog."""
    comment = (state["human_feedback"].get("comment") or "").strip()
    if not comment:
        return {"review_notice": "Write what you want changed."}
    return build_draft(_rewrite_full(state, comment), state.get("sources", []))


def complete_run(state: BlogState) -> dict:
    return {"status": RunStatus.completed.value}