"""Each user connects their own publishing accounts. Credentials are tested
before they are saved, stored encrypted, and never returned by the API."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.ratelimit import rate_limit
from app.db.models import User
from app.db.session import get_session
from app.services.integrations import (
    Credentials,
    delete_integration,
    list_integrations,
    save_integration,
)
from app.services.publishers import PUBLISHERS, PublisherError

router = APIRouter(prefix="/me/integrations", tags=["integrations"])

Platform = Literal["wordpress", "devto"]
# every save makes a call to the platform, so keep it from being used as a proxy
save_limit = Depends(rate_limit("integrations-save", 20, 3600))


class WordPressConnect(BaseModel):
    url: str = Field(max_length=300, examples=["https://myblog.com"])
    username: str = Field(max_length=100)
    app_password: str = Field(min_length=1, max_length=200)


class DevToConnect(BaseModel):
    api_key: str = Field(min_length=1, max_length=200)


def _connect(session: Session, user: User, platform: str, settings: dict, secret: str) -> dict:
    publisher = PUBLISHERS[platform]
    try:
        clean = publisher.clean_settings(settings)
        account = publisher.verify(Credentials(platform, clean, secret))
    except PublisherError as exc:
        raise HTTPException(422, str(exc))
    save_integration(session, user.id, platform, {**clean, "account": account}, secret)
    return {"platform": platform, "connected": True, "account": account}


@router.get("")
def my_integrations(session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    """Connected platforms with their non-secret details. Secrets are never returned."""
    return [
        {"platform": row.platform, **(row.settings or {}), "connected_at": row.created_at}
        for row in list_integrations(session, user.id)
    ]


@router.put("/wordpress", dependencies=[save_limit])
def connect_wordpress(
    body: WordPressConnect,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """Use an Application Password (WordPress: Users → Profile → Application Passwords),
    not your login password."""
    return _connect(
        session, user, "wordpress", {"url": body.url, "username": body.username}, body.app_password.strip()
    )


@router.put("/devto", dependencies=[save_limit])
def connect_devto(
    body: DevToConnect,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    """API key from dev.to: Settings → Extensions → DEV Community API Keys."""
    return _connect(session, user, "devto", {}, body.api_key.strip())


@router.delete("/{platform}", status_code=204)
def disconnect(
    platform: Platform,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    if not delete_integration(session, user.id, platform):
        raise HTTPException(404, f"{platform} is not connected.")
    return Response(status_code=204)
