"""Pre-deploy readiness check. Prints OK / WARN / FAIL and never prints secret values.

  python -m scripts.predeploy_check          checks the current environment (.env)
  python -m scripts.predeploy_check --live   also makes one tiny LLM call
"""
import sys

import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.config import settings

failures = 0


def report(status: str, label: str) -> None:
    global failures
    failures += status == "FAIL"
    print(f"{status:<5} {label}")


def check(ok: bool, label: str) -> None:
    report("OK" if ok else "FAIL", label)


check(len(settings.jwt_secret) >= 32, "JWT_SECRET is set (32+ characters)")
check(bool(settings.cerebras_api_key), "CEREBRAS_API_KEY is set")
check(bool(settings.tavily_api_key), "TAVILY_API_KEY is set")
check(
    all([settings.fast_model, settings.strong_model, settings.worker_model, settings.evaluator_model]),
    "all four model IDs are set",
)
report("OK" if not settings.allow_registration else "WARN", "ALLOW_REGISTRATION=false (invite-only)")
report("OK" if settings.max_runs_per_day <= 5 else "WARN", f"MAX_RUNS_PER_DAY is {settings.max_runs_per_day}")
try:
    from app.core.crypto import require_encryption_key

    require_encryption_key()
    check(True, "ENCRYPTION_KEY is set and valid")
except RuntimeError:
    check(False, "ENCRYPTION_KEY is set and valid")

local_db = any(h in settings.database_url for h in ("localhost", "127.0.0.1", "@db:"))
if not local_db:
    check("sslmode=" in settings.database_url, "remote DATABASE_URL has sslmode set")

try:
    head = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
    with psycopg.connect(settings.psycopg_url, connect_timeout=20) as conn:
        check(conn.execute("select 1").fetchone() == (1,), "database connection works")
        try:
            current = conn.execute("select version_num from alembic_version").fetchone()
            check(current is not None and current[0] == head, f"database is migrated to the latest version ({head})")
        except psycopg.errors.UndefinedTable:
            report("FAIL", "database has no migrations applied yet (run: alembic upgrade head)")
except Exception as exc:
    report("FAIL", f"database connection failed: {type(exc).__name__}")

if "--live" in sys.argv:
    try:
        from app.llm.factory import ModelRole, get_llm

        answer = get_llm(ModelRole.fast).invoke("Reply with one word: ok").text
        check(bool(answer.strip()), "live LLM call works")
    except Exception as exc:
        report("FAIL", f"live LLM call failed: {type(exc).__name__}")

print("\nREADY" if failures == 0 else f"\n{failures} problem(s) to fix")
sys.exit(1 if failures else 0)