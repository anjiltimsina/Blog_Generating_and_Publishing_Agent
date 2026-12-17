"""Generated pictures live in the database, not on the server's disk: Render wipes its disk
on every deploy, and dev.to and WordPress need a public link they can load."""
import re
import uuid

from sqlalchemy import delete

from app.core.config import settings
from app.db.models import RunImage

EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
# matches the links this server hands out, so publishers can find our pictures in a post
IMAGE_LINK = re.compile(r"https?://[^\s\"')]+/images/([0-9a-f]{32})\.(?:png|jpg|webp)")


def image_url(image_id: str, mime: str) -> str:
    return f"{settings.public_base_url.rstrip('/')}/images/{image_id}.{EXTENSIONS.get(mime, 'png')}"


def save_image(session_factory, run_id: str | None, data: bytes, mime: str) -> str:
    """Store one picture and return its public link."""
    image_id = uuid.uuid4().hex
    with session_factory() as session:
        session.add(RunImage(id=image_id, run_id=run_id, mime=mime, data=data))
        session.commit()
    return image_url(image_id, mime)


def load_image(session, image_id: str) -> RunImage | None:
    return session.get(RunImage, image_id)


def delete_run_images(session, run_id: str) -> None:
    session.execute(delete(RunImage).where(RunImage.run_id == run_id))