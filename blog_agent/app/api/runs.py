import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Body, Depends, File, Form, HTTPException, UploadFile
from fastapi import Response
from app.services.blog_format import build_html_page, extract_title, slugify

from langgraph.types import Command
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.services.progress import research_progress

from app.api.deps import get_current_user
from app.api.runtime import runtime
from app.core.config import settings
from app.db.models import Run, User
from app.db.session import get_session
from app.graph.builder import run_config
from app.graph.nodes.output import publish_to_platforms
from app.schemas.blog import (
    BlogRequest,
    ImageDensity,
    OutputDecision,
    ResearchDepth,
    ReviewDecision,
    RunStatus,
    SubTopicsDecision,
)
from app.services.integrations import connected_platforms
from app.services.reference import extract_pdf_text
from app.services.runs import claim_run, execute, pause_info

from app.services.ai_settings import get_ai_config

from app.services.image_store import delete_run_images
from app.services.usage import usage_for_run, usage_totals

router = APIRouter(prefix="/runs", tags=["runs"])

MAX_PDFS = 3
MAX_PDF_BYTES = 10 * 1024 * 1024
WAITING = RunStatus.waiting_for_approval.value

# which answer model belongs to which question the graph asks
DECISIONS = {
    "approve_sub_topics": SubTopicsDecision,
    "review_blog": ReviewDecision,
    "choose_output": OutputDecision,
}
MEDIA_TYPES = {"md": "text/markdown", "html": "text/html"}


def _get_run(session: Session, run_id: str, user: User) -> Run:
    """Someone else's run looks exactly like a run that doesn't exist."""
    run = session.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(404, "Run not found")
    return run


def _summary(run: Run) -> dict:
    return {
        "run_id": run.id,
        "topic": run.topic,
        "status": run.status,
        "created_at": run.created_at.isoformat(),
    }


def _read_pdfs(files: list[UploadFile]) -> str:
    files = [f for f in files if f.filename]  # Swagger sends an empty part when none is chosen
    if len(files) > MAX_PDFS:
        raise HTTPException(422, f"At most {MAX_PDFS} PDF files.")
    parts = []
    for f in files:
        data = f.file.read(MAX_PDF_BYTES + 1)
        if len(data) > MAX_PDF_BYTES:
            raise HTTPException(413, f"'{f.filename}' is larger than {MAX_PDF_BYTES // 1024 // 1024} MB.")
        if not data.startswith(b"%PDF"):
            raise HTTPException(422, f"'{f.filename}' is not a PDF.")
        try:
            text = extract_pdf_text(data)
        except Exception:
            raise HTTPException(422, f"Could not read '{f.filename}'.")
        if text:
            parts.append(f"### Uploaded file: {Path(f.filename).name}\n{text}")
    return "\n\n".join(parts)


@router.post("", status_code=202)
def start_run(
    background: BackgroundTasks,
    topic: str = Form(...),
    title: str | None = Form(None),
    num_sections: int = Form(settings.default_num_sections),
    image_density: ImageDensity = Form(ImageDensity.medium),
    research_depth: ResearchDepth = Form(ResearchDepth.medium),
    search_keywords: list[str] = Form([]),
    reference_urls: list[str] = Form([]),
    pdfs: list[UploadFile] = File([]),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    since = datetime.now(timezone.utc) - timedelta(days=1)
    used_today = session.scalar(
        select(func.count()).select_from(Run).where(Run.user_id == user.id, Run.created_at >= since)
    )
    if used_today >= settings.max_runs_per_day:
        raise HTTPException(429, f"Daily limit of {settings.max_runs_per_day} runs reached.")
    
    if get_ai_config(session, user.id) is None:
        raise HTTPException(400, "Add your AI key on the Accounts page first.")

    try:
        req = BlogRequest(
            topic=topic,
            title=title or None,
            num_sections=num_sections,
            image_density=image_density,
            research_depth=research_depth,
            search_keywords=[k.strip() for k in search_keywords if k.strip()],
            reference_urls=[u.strip() for u in reference_urls if u.strip()],
        )
    except ValidationError as exc:
        raise HTTPException(422, json.loads(exc.json()))

    reference_text = _read_pdfs(pdfs)

    run = Run(topic=req.topic, status=RunStatus.running.value, user_id=user.id)
    session.add(run)
    session.commit()

    background.add_task(
        execute,
        run.id,
        {
            "topic": req.topic,
            "title": req.title,
            "num_sections": req.num_sections,
            "image_density": req.image_density.value,
            "research_depth": req.research_depth.value,
            "search_keywords": req.search_keywords,
            "reference_urls": req.reference_urls,
            "reference_text": reference_text,
            "user_id": user.id,
        },
    )
    return {"run_id": run.id, "status": run.status}


@router.get("")
def list_runs(
    limit: int = 20,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rows = session.scalars(
        select(Run)
        .where(Run.user_id == user.id)
        .order_by(Run.created_at.desc())
        .limit(min(limit, 100))
    )
    runs = list(rows)
    usage = usage_totals(session, [r.id for r in runs])
    return [{**_summary(r), "usage": usage.get(r.id)} for r in runs]

@router.get("/{run_id}")
def get_run(
    run_id: str,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    run = _get_run(session, run_id, user)
    snapshot = runtime.graph.get_state(run_config(run_id))
    values = snapshot.values or {}
    return {
        **_summary(run),
        "error": run.error,
        "pause": pause_info(snapshot) if run.status == WAITING else None,
        "warnings": values.get("warnings", []),
        "downloads": ["md", "html"] if values.get("draft_markdown") else [],
        "publications": run.publications or [],
        "progress": research_progress(session, run_id, values.get("sub_topics") or []),
        "usage": usage_for_run(session, run_id),
    }


@router.post("/{run_id}/resume", status_code=202)
def resume_run(
    run_id: str,
    background: BackgroundTasks,
    payload: dict = Body(...),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    run = _get_run(session, run_id, user)
    if run.status != WAITING:
        raise HTTPException(409, f"This run is '{run.status}', not waiting for an answer.")

    pause = pause_info(runtime.graph.get_state(run_config(run_id)))
    model = DECISIONS.get(pause["type"]) if pause else None
    if model is None:
        raise HTTPException(409, "This run has no pending question.")

    try:
        decision = model.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(422, json.loads(exc.json()))
    if isinstance(decision, OutputDecision):
        unknown = [p for p in decision.platforms if p not in connected_platforms(session, user.id)]
        if unknown:
            raise HTTPException(422, f"Platforms not connected to your account: {unknown}")

    if not claim_run(session, run_id, {WAITING}):
        raise HTTPException(409, "This run was just resumed by another request.")
    background.add_task(
        execute, run_id, Command(resume=decision.model_dump(mode="json", exclude_none=True))
    )
    return {"run_id": run_id, "status": RunStatus.running.value}


@router.get("/{run_id}/files/{fmt}")
def download(
    run_id: str,
    fmt: Literal["md", "html"],
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Built from the saved draft, so it works even after the server restarts."""
    _get_run(session, run_id, user)
    values = runtime.graph.get_state(run_config(run_id)).values or {}
    markdown_text = values.get("draft_markdown")
    if not markdown_text:
        raise HTTPException(404, "There is no draft to download yet.")

    title = values.get("publish_title") or extract_title(markdown_text)
    if fmt == "md":
        body = markdown_text
    else:
        body = build_html_page(title, values.get("publish_description", ""), values.get("draft_html", ""))
    return Response(
        body,
        media_type=f"{MEDIA_TYPES[fmt]}; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{slugify(title)}.{fmt}"'},
    )

@router.delete("/{run_id}", status_code=204)
def delete_run(
    run_id: str,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Delete a blog: its record, progress history, saved draft and exported files.
    Posts already on dev.to or WordPress stay there."""
    run = _get_run(session, run_id, user)
    if run.status == RunStatus.running.value:
        raise HTTPException(409, "The agent is still working on this blog. Delete it once it has stopped.")

    graph = runtime.graph
    values = graph.get_state(run_config(run_id)).values or {}
    for path in (values.get("exports") or {}).values():
        Path(path).unlink(missing_ok=True)
    checkpointer = getattr(graph, "checkpointer", None)
    if checkpointer is not None:
        checkpointer.delete_thread(run_id)  # the saved draft and every step of the run

    delete_run_images(session, run_id)  # its pictures stop being served

    session.delete(run)  # progress events go with it (ON DELETE CASCADE)
    session.commit()
    return Response(status_code=204)

class PublishRequest(BaseModel):
    platforms: list[str] = Field(min_length=1)
    publish_as_draft: bool = True


@router.post("/{run_id}/publish")
def publish_again(
    run_id: str,
    body: PublishRequest,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Publish a finished blog to more platforms, or retry a failed publish."""
    run = _get_run(session, run_id, user)
    if run.status != RunStatus.completed.value:
        raise HTTPException(409, "Only completed runs can be published.")
    unknown = [p for p in body.platforms if p not in connected_platforms(session, user.id)]
    if unknown:
        raise HTTPException(422, f"Platforms not connected to your account: {unknown}")

    values = runtime.graph.get_state(run_config(run_id)).values
    out = publish_to_platforms(
        {
            **values,
            "user_id": user.id,  # runs started before this update have no user_id in state
            "publish_platforms": body.platforms,
            "publish_as_draft": body.publish_as_draft,
        }
    )
    run.publications = (run.publications or []) + out["published"]
    session.commit()
    return {"published": out["published"], "warnings": out["warnings"]}


@router.post("/{run_id}/retry", status_code=202)
def retry_run(
    run_id: str,
    background: BackgroundTasks,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Continue a failed run from its last checkpoint."""
    _get_run(session, run_id, user)
    if not runtime.graph.get_state(run_config(run_id)).next:
        raise HTTPException(409, "Nothing to continue; start a new run instead.")
    if not claim_run(session, run_id, {RunStatus.failed.value}):
        raise HTTPException(409, "Only failed runs can be retried.")
    background.add_task(execute, run_id, None)
    return {"run_id": run_id, "status": RunStatus.running.value}