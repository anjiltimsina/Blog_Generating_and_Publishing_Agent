import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.runs import router as runs_router
from app.api.runtime import start_runtime, stop_runtime
from app.services.runs import mark_stale_runs_failed
from fastapi.responses import RedirectResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")






@asynccontextmanager
async def lifespan(app: FastAPI):
    start_runtime()
    mark_stale_runs_failed()
    yield
    stop_runtime()


app = FastAPI(title="Blog Agent", lifespan=lifespan)
app.include_router(runs_router)

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")

@app.get("/health")
def health():
    return {"status": "ok"}