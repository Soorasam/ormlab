from __future__ import annotations

import time
from typing import Literal

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Base,
    Author,
    fill,
    n_plus_one,
    with_selectinload,
    with_joinedload,
)

Mode = Literal["n1", "selectin", "joined"]

MODES = {
    "n1": ("N+1", n_plus_one),
    "selectin": ("selectinload", with_selectinload),
    "joined": ("joinedload", with_joinedload),
}

AUTHORS = 20
BOOKS_PER_AUTHOR = 5
BENCH_REPEATS = 5
SIM_REPEATS = 3
MAX_AUTHORS = 200
MAX_BOOKS = 20


def _prepare(authors: int, books_per_author: int):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    fill(session, authors=authors, books_per_author=books_per_author)
    return engine, session


def _normalize(sql: str) -> str:
    return " ".join(str(sql).split())


def _measure(mode: Mode, repeats: int, authors: int, books_per_author: int):
    label, fn = MODES[mode]
    best = float("inf")
    readings = []
    last_queries: list[str] = []

    for _ in range(repeats):
        engine, session = _prepare(authors, books_per_author)
        statements: list[str] = []

        @event.listens_for(engine, "before_cursor_execute")
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(_normalize(statement))

        started = time.perf_counter()
        fn(session)
        elapsed = (time.perf_counter() - started) * 1000.0
        best = min(best, elapsed)
        readings.append(elapsed)
        last_queries = statements
        session.close()
        engine.dispose()

    average = sum(readings) / len(readings)
    return {
        "mode": mode,
        "label": label,
        "authors": authors,
        "books_per_author": books_per_author,
        "total_books": authors * books_per_author,
        "select_count": len(last_queries),
        "time_ms": round(average, 3),
        "best_ms": round(best, 3),
        "queries": last_queries[:40],
    }


def run_mode(
    mode: Mode = "n1",
    authors: int = AUTHORS,
    books_per_author: int = BOOKS_PER_AUTHOR,
) -> dict:
    if mode not in MODES:
        raise ValueError(f"Unknown mode: {mode}")
    authors = max(1, min(int(authors), MAX_AUTHORS))
    books_per_author = max(1, min(int(books_per_author), MAX_BOOKS))
    return _measure(mode, SIM_REPEATS, authors, books_per_author)


_bench_cache: dict = {}


def benchmark(
    authors: int = AUTHORS,
    books_per_author: int = BOOKS_PER_AUTHOR,
) -> dict:
    authors = max(1, min(int(authors), MAX_AUTHORS))
    books_per_author = max(1, min(int(books_per_author), MAX_BOOKS))
    key = (authors, books_per_author)
    now = time.time()
    cached = _bench_cache.get(key)
    if cached is not None and now - cached["at"] < 60:
        return cached["data"]

    rows = []
    for mode in ("n1", "selectin", "joined"):
        data = _measure(mode, BENCH_REPEATS, authors, books_per_author)
        rows.append({
            "mode": mode,
            "label": data["label"],
            "best_ms": data["best_ms"],
            "avg_ms": data["time_ms"],
            "select_count": data["select_count"],
        })

    result = {
        "method": f"{authors} авторов × {books_per_author} книг · SQLite in-memory · {BENCH_REPEATS} повторов",
        "authors": authors,
        "books_per_author": books_per_author,
        "rows": rows,
    }
    _bench_cache[key] = {"at": now, "data": result}
    return result


def sample_authors(limit: int = 5, books: int = 3) -> list[dict]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    try:
        fill(session, authors=limit, books_per_author=books)
        authors = session.scalars(
            select(Author).options(selectinload(Author.books))
        ).all()
        return [
            {
                "id": a.id,
                "name": a.name,
                "books": [
                    {"id": b.id, "title": b.title, "year": b.year}
                    for b in a.books
                ],
            }
            for a in authors
        ]
    finally:
        session.close()
        engine.dispose()