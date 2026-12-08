from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import settings


def create_checkpointer() -> tuple[PostgresSaver, ConnectionPool]:
    """Postgres-backed graph state, so paused runs survive restarts.
    Returns the pool too, so the caller can close it on shutdown."""
    pool = ConnectionPool(
        conninfo=settings.psycopg_url,
        max_size=10,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        open=False,
        check=ConnectionPool.check_connection,  # drops dead connections after Neon sleeps
    )
    pool.open()
    saver = PostgresSaver(pool)
    saver.setup()  # creates the checkpoint tables on first use
    return saver, pool