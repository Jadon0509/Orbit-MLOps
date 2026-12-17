"""Run the model locally, or publish deterministic example outputs without a server."""
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles

import engine

api = FastAPI(title=engine.TITLE, version="2")
PUBLIC = Path("public")


@api.get("/health")
def health():
    return {"status": "ready"}


@api.post("/analyze")
async def analyze(request: Request):
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        raise HTTPException(415, "Use JSON")
    if not request.headers.get("content-length", "").isdigit() or int(request.headers["content-length"]) > 524288:
        raise HTTPException(413, "Use a smaller JSON body")
    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise ValueError()
        return engine.run(payload)
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise HTTPException(400, "Check your input format and permissions") from None


if PUBLIC.is_dir():
    api.mount("/", StaticFiles(directory=PUBLIC, html=True), name="dashboard")


if __name__ == "__main__":
    PUBLIC.mkdir(exist_ok=True)
    results = engine.scenarios()
    report = dict(title=engine.TITLE, tag=engine.TAG, stages=engine.STAGES, results=results,
                  local=os.getenv("LOCAL_MODE") == "1")
    encoded = json.dumps(report, allow_nan=False, indent=2)
    (PUBLIC / "results.json").write_text(encoded)
    (PUBLIC / "index.html").write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{engine.TITLE} · Harshit Singh Jadon</title><div id="root"></div>
<script src="./bundle.js"></script></html>""")
    print({k: r.get("correct", r["stats"]) for k, r in results.items()})
