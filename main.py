from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from service import benchmark, run_mode, sample_authors

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

app = FastAPI(
    title="ORMLab API",
    version="1.0.0",
    description="Демо SQLAlchemy: Unit of Work, N+1 и стратегии загрузки связей.",
)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


class SimulateRequest(BaseModel):
    mode: Literal["n1", "selectin", "joined"] = "n1"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(ROOT / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/simulate")
def simulate(payload: SimulateRequest):
    try:
        return run_mode(payload.mode)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/benchmark")
def bench():
    return benchmark()


@app.post("/api/tests")
def run_tests(request: Request):
    if request.client and request.client.host not in ("127.0.0.1", "::1"):
        raise HTTPException(status_code=403, detail="Only localhost")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--color=no"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="pytest timeout") from exc
    output = (result.stdout + "\n" + result.stderr).strip()
    return {
        "ok": result.returncode == 0,
        "exit_code": result.returncode,
        "output": output[-4000:],
    }


@app.get("/api/authors")
def authors():
    return {"authors": sample_authors()}