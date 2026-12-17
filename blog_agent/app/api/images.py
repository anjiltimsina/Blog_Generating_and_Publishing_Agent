"""Public links for generated pictures, so dev.to, WordPress and readers can load them.
No login: the 32-character random id is the only way to find a picture."""
import re

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.services.image_store import load_image

router = APIRouter(tags=["images"])
_NAME = re.compile(r"^([0-9a-f]{32})\.(png|jpg|webp)$")


@router.get("/images/{name}")
def get_image(name: str, session: Session = Depends(get_session)):
    match = _NAME.match(name)
    image = load_image(session, match.group(1)) if match else None
    if image is None:
        raise HTTPException(404, "Image not found")
    return Response(
        content=image.data,
        media_type=image.mime,
        headers={"Cache-Control": "public, max-age=31536000, immutable", "X-Content-Type-Options": "nosniff"},
    )