import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.runs import router as runs_router
from app.api.runtime import start_runtime, stop_runtime
from app.services.runs import mark_stale_runs_failed
from fastapi.responses import RedirectResponse
from app.api.auth import router as auth_router
from app.core.security import require_jwt_secret
from app.core.cors import configure_cors



logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")






@asynccontextmanager
async def lifespan(app: FastAPI):
    require_jwt_secret()
    start_runtime()
    mark_stale_runs_failed()
    yield
    stop_runtime()


app = FastAPI(title="Blog Agent", lifespan=lifespan)

app = FastAPI(title="Blog Agent", lifespan=lifespan)
configure_cors(app)

app.include_router(runs_router)
app.include_router(auth_router)

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")

@app.get("/health")
def health():
    return {"status": "ok"}