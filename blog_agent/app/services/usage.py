"""Token usage per blog. A callback on the run records every model call as a progress
event (stage, model, tokens); the API folds those into totals per stage and a cost."""
from collections import defaultdict
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import RunEvent
from app.llm.context import AIConfig
from app.services.pricing import cost_usd, image_cost_usd
from app.services.progress import report

STAGES = ("plan", "research", "writing", "review", "publish")  # "images" is counted apart
_NODE_STAGE = {
    "plan_research": "plan",
    "research_worker": "research",
    "generate_blog": "writing",
    "evaluate_blog": "review",
    "auto_revise": "review",
    "human_review": "review",
    "apply_selection_edit": "review",
    "apply_prompt_edit": "review",
    "prepare_publish_meta": "publish",
}


def _tokens(response) -> tuple[int, int]:
    """Input and output tokens of one model call, from whichever field the provider fills."""
    for generations in response.generations:
        for generation in generations:
            meta = getattr(getattr(generation, "message", None), "usage_metadata", None)
            if meta:
                return int(meta.get("input_tokens", 0)), int(meta.get("output_tokens", 0))
    usage = (response.llm_output or {}).get("token_usage") or (response.llm_output or {}).get("usage") or {}
    return int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))


class UsageRecorder(BaseCallbackHandler):
    """Attached to a run's graph config, so every model call inside every node reports here."""

    def __init__(self, run_id: str, ai: AIConfig):
        self.blog_run_id, self.ai = run_id, ai
        self._stage: dict[UUID, str] = {}

    def _remember(self, run_id: UUID, metadata: dict | None) -> None:
        node = (metadata or {}).get("langgraph_node", "")
        self._stage[run_id] = _NODE_STAGE.get(node, "other")

    def on_chat_model_start(self, serialized, messages, *, run_id, metadata=None, **kwargs):
        self._remember(run_id, metadata)

    def on_llm_start(self, serialized, prompts, *, run_id, metadata=None, **kwargs):
        self._remember(run_id, metadata)

    def on_llm_end(self, response, *, run_id, **kwargs):
        input_tokens, output_tokens = _tokens(response)
        report(
            self.blog_run_id,
            "usage",
            stage=self._stage.pop(run_id, "other"),
            provider=self.ai.provider,
            model=self.ai.model,
            input=input_tokens,
            output=output_tokens,
        )


def _summarize(events: list[dict]) -> dict | None:
    if not events:
        return None
    text = [e for e in events if e["stage"] != "images"]
    pictures = [e for e in events if e["stage"] == "images"]

    stages: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    total_in = total_out = 0
    text_cost: float | None = 0.0
    for e in text:
        stages[e["stage"]][0] += e["input"]
        stages[e["stage"]][1] += e["output"]
        total_in += e["input"]
        total_out += e["output"]
        call_cost = cost_usd(e["provider"], e["model"], e["input"], e["output"])
        text_cost = None if call_cost is None or text_cost is None else text_cost + call_cost

    images = None
    if pictures:
        count = sum(e["images"] for e in pictures)
        last_image = pictures[-1]
        images = {
            "count": count,
            "provider": last_image["provider"],
            "model": last_image["model"],
            "cost_usd": image_cost_usd(last_image["provider"], last_image["model"], count),
        }

    # the total counts what we can price; "partial" means some pictures have no known price
    image_cost = images["cost_usd"] if images else 0.0
    cost = None if text_cost is None else text_cost + (image_cost or 0.0)
    last = (text or pictures)[-1]
    order = [s for s in STAGES if s in stages] + [s for s in stages if s not in STAGES]
    return {
        "provider": last["provider"],
        "model": last["model"],
        "input_tokens": total_in,
        "output_tokens": total_out,
        "total_tokens": total_in + total_out,
        "calls": len(text),
        "cost_usd": round(cost, 4) if cost is not None else None,
        "cost_partial": cost is not None and images is not None and image_cost is None,
        "stages": [{"stage": s, "input_tokens": stages[s][0], "output_tokens": stages[s][1]} for s in order],
        "images": {**images, "cost_usd": round(images["cost_usd"], 4) if images["cost_usd"] is not None else None}
        if images else None,
    }


def _usage_events(session: Session, run_ids: list[str]) -> dict[str, list[dict]]:
    rows = session.execute(
        select(RunEvent.run_id, RunEvent.data)
        .where(RunEvent.run_id.in_(run_ids), RunEvent.kind == "usage")
        .order_by(RunEvent.id)
    )
    grouped: dict[str, list[dict]] = defaultdict(list)
    for run_id, data in rows:
        d = data or {}
        grouped[run_id].append({
            "stage": d.get("stage", "other"), "provider": d.get("provider", ""), "model": d.get("model", ""),
            "input": int(d.get("input", 0)), "output": int(d.get("output", 0)), "images": int(d.get("images", 0)),
        })
    return grouped


def usage_for_run(session: Session, run_id: str) -> dict | None:
    """Full usage of one blog: totals, cost and a line per stage. None if nothing was recorded."""
    return _summarize(_usage_events(session, [run_id]).get(run_id, []))


def usage_totals(session: Session, run_ids: list[str]) -> dict[str, dict]:
    """Just the totals, for the My blogs list (one query for all rows)."""
    out = {}
    for run_id, events in _usage_events(session, run_ids).items():
        summary = _summarize(events)
        out[run_id] = {
            "total_tokens": summary["total_tokens"],
            "cost_usd": summary["cost_usd"],
            "cost_partial": summary["cost_partial"],
            "images": summary["images"]["count"] if summary["images"] else 0,
        }
    return out