"""Live progress of a run: research workers report what they are doing, the
frontend shows it as one card per section. Reporting never breaks a run."""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import RunEvent

log = logging.getLogger(__name__)


def run_id_of(config: dict | None) -> str | None:
    return ((config or {}).get("configurable") or {}).get("thread_id")


def report(run_id: str | None, kind: str, sub_topic_id: str | None = None, **data) -> None:
    """Save one progress event. Silently skipped without a run id (tests, scripts)."""
    if not run_id:
        return
    from app.api.runtime import runtime  # imported here: the runtime imports the graph

    try:
        with runtime.session_factory() as session:
            session.add(RunEvent(run_id=run_id, kind=kind, sub_topic_id=sub_topic_id, data=data or None))
            session.commit()
    except Exception:
        log.warning("Could not save progress event %s for run %s", kind, run_id, exc_info=True)


def research_progress(session: Session, run_id: str, sub_topics: list[dict]) -> dict:
    """Fold the events into what the frontend shows: one card per section, plus the stage."""
    cards = {
        t["id"]: {"id": t["id"], "title": t["title"], "status": "waiting", "query": None,
                  "sources": None, "score": None, "attempt": 0}
        for t in sub_topics
    }
    writing = False
    events = session.scalars(select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id))
    for event in events:
        data = event.data or {}
        if event.kind == "writing":
            writing = True
            continue
        card = cards.get(event.sub_topic_id or "")
        if card is None:
            continue
        if event.kind == "query":
            card.update(status="searching", query=data.get("query"), attempt=data.get("attempt", 0), sources=None)
        elif event.kind == "sources":
            card.update(status="reading", sources=data.get("count"))
        elif event.kind == "scored":
            card.update(status="checking", score=data.get("score"))
        elif event.kind == "done":
            card.update(status="done", score=data.get("score"))
        elif event.kind == "failed":
            card.update(status="failed")
    return {"sections": list(cards.values()), "writing": writing}