import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.auth import router as auth_router
from app.api.integrations import router as integrations_router
from app.api.runs import router as runs_router
from app.api.runtime import start_runtime, stop_runtime
from app.core.cors import configure_cors
from app.core.crypto import require_encryption_key
from app.core.security import require_jwt_secret
from app.services.runs import mark_stale_runs_failed
from app.api.ai import router as ai_router
from app.api.images import router as images_router
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    require_jwt_secret()
    require_encryption_key()
    start_runtime()
    mark_stale_runs_failed()
    yield
    stop_runtime()


app = FastAPI(title="Blog Agent", lifespan=lifespan)
configure_cors(app)

app.include_router(runs_router)
app.include_router(auth_router)
app.include_router(integrations_router)
app.include_router(ai_router)
app.include_router(images_router)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health")
def health():
    return {"status": "ok"}
