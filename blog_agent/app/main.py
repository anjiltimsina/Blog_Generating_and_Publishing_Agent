from fastapi import FastAPI

app = FastAPI(title="Blog Agent")


@app.get("/health")
def health():
    return {"status": "ok"}