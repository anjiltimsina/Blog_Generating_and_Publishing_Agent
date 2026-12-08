import os
import time

import httpx

BASE = os.environ.get("API_URL", "http://127.0.0.1:8000")
EMAIL = os.environ.get("API_EMAIL", "tester@mail.com")
PASSWORD = os.environ.get("API_PASSWORD", "a-long-test-password")

c = httpx.Client(base_url=BASE, timeout=120)  # a sleeping free server needs ~1 minute to wake
print("testing", BASE)

c.post("/auth/register", json={"email": EMAIL, "password": PASSWORD})  # ignored if closed or existing
login = c.post("/auth/login", data={"username": EMAIL, "password": PASSWORD})
login.raise_for_status()
c.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

def post(url: str, **kwargs) -> httpx.Response:
    response = c.post(url, **kwargs)
    if response.status_code >= 400:
        raise SystemExit(f"{url} -> {response.status_code}: {response.text[:300]}")
    return response


def wait(run_id: str) -> dict:
    """Poll until the run needs an answer, finishes, or fails."""
    start = time.time()
    while True:
        run = c.get(f"/runs/{run_id}").json()
        if run["status"] == "failed":
            raise SystemExit(f"\nRun failed: {run['error']}")
        if run["status"] != "running":
            print()
            return run
        print(f"   ...working ({int(time.time() - start)}s)", end="\r")
        time.sleep(3)

run_id = c.post(
    "/runs",
    data={
        "topic": "How solar energy is changing rural Nepal",
        "num_sections": "3",
        "research_depth": "low",
        "search_keywords": ["Nepal solar"],
    },
).json()["run_id"]
print("started", run_id)

run = wait(run_id)
print("1)", run["status"], "->", run["pause"]["type"])
c.post(f"/runs/{run_id}/resume", json={"approved": True})

run = wait(run_id)
print("2)", run["status"], "->", run["pause"]["type"], "| score", run["pause"]["evaluator_score"])
c.post(f"/runs/{run_id}/resume", json={"action": "approve"})

run = wait(run_id)
print("3)", run["status"], "->", run["pause"]["type"], "| platforms", run["pause"]["available_platforms"])
c.post(f"/runs/{run_id}/resume", json={"platforms": []})  # download only

run = wait(run_id)
print("4)", run["status"], "| downloads", run["downloads"], "| warnings", run["warnings"])

print(c.get(f"/runs/{run_id}/files/md").text[:400])