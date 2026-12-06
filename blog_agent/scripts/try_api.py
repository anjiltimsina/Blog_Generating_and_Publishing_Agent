import time

import httpx

c = httpx.Client(base_url="http://127.0.0.1:8000", timeout=60)


def wait(run_id: str) -> dict:
    """Poll until the run needs an answer, finishes, or fails."""
    while True:
        run = c.get(f"/runs/{run_id}").json()
        if run["status"] != "running":
            return run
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