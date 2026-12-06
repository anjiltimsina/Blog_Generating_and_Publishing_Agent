from app.db.checkpointer import create_checkpointer
from app.db.session import SessionLocal
from app.graph.builder import build_graph


class Runtime:
    """The one compiled graph + database connections shared by all requests."""

    graph = None
    pool = None
    session_factory = SessionLocal


runtime = Runtime()


def start_runtime() -> None:
    saver, pool = create_checkpointer()
    runtime.pool = pool
    runtime.graph = build_graph(saver)


def stop_runtime() -> None:
    if runtime.pool is not None:
        runtime.pool.close()