import logging

from sqlalchemy import update

from app.api.runtime import runtime
from app.llm.context import use_ai
from app.services.ai_settings import configs_for_run
from app.services.usage import UsageRecorder
from app.db.models import Run
from app.graph.builder import run_config
from app.schemas.blog import RunStatus

log = logging.getLogger(__name__)


def claim_run(session, run_id: str, allowed: set[str]) -> bool:
    """Atomically switch a run to 'running'. False if it wasn't in an allowed status,
    which is how double-clicks and duplicate requests are rejected."""
    result = session.execute(
        update(Run)
        .where(Run.id == run_id, Run.status.in_(allowed))
        .values(status=RunStatus.running.value, error=None)
    )
    session.commit()
    return result.rowcount == 1


def _finish(run_id: str, status: str, error: str | None = None, publications=None) -> None:
    with runtime.session_factory() as session:
        run = session.get(Run, run_id)
        run.status, run.error = status, error
        if publications is not None:
            run.publications = publications
        session.commit()


NO_KEY = "No AI key is saved for your account. Add one on the Accounts page, then click Continue."


def execute(run_id: str, graph_input) -> None:
    """Run the graph until its next pause or its end. Runs in a background thread.
    graph_input: initial state, a Command(resume=...), or None (continue from checkpoint).
    Every model call uses the run owner's own key and is counted for the usage panel."""
    with runtime.session_factory() as session:
        ai, images = configs_for_run(session, run_id)
    if ai is None:
        _finish(run_id, RunStatus.failed.value, error=NO_KEY)
        return

    config = {**run_config(run_id), "callbacks": [UsageRecorder(run_id, ai)]}
    try:
        with use_ai(ai, images):
            result = runtime.graph.invoke(graph_input, config)
    except Exception as exc:
        log.exception("Run %s failed", run_id)
        message = f"{type(exc).__name__}: {exc}".replace(ai.api_key, "[your key]")
        if images is not None:
            message = message.replace(images.api_key, "[your key]")
        _finish(run_id, RunStatus.failed.value, error=message[:500])
        return
    if result.get("__interrupt__"):
        _finish(run_id, RunStatus.waiting_for_approval.value)
    else:
        _finish(run_id, RunStatus.completed.value, publications=result.get("published", []))


def pause_info(snapshot) -> dict | None:
    """The question a paused run is waiting on, read straight from its checkpoint."""
    for task in snapshot.tasks:
        if task.interrupts:
            return task.interrupts[0].value
    return None


def mark_stale_runs_failed() -> None:
    """Runs still 'running' at startup were killed with the old server. /retry continues them.
    (With several server instances this would need a heartbeat instead.)"""
    with runtime.session_factory() as session:
        session.execute(
            update(Run)
            .where(Run.status == RunStatus.running.value)
            .values(
                status=RunStatus.failed.value,
                error="The server restarted while this run was in progress. Use /retry to continue.",
            )
        )
        session.commit()