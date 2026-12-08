from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from service import benchmark, run_mode, sample_authors

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"

app = FastAPI(
    title="ORM Lab API",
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


@app.get("/api/authors")
def authors():
    return {"authors": sample_authors()}