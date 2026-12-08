# -*- coding: utf-8 -*-
"""Считаем только запросы на чтение, без этапа заполнения базы."""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.models import (
    Base, fill, n_plus_one, with_selectinload, with_joinedload,
)


def prepare():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    fill(session)
    return engine, session


def measure(fn, repeats: int = 7):
    best, readings, queries = 1e9, [], 0
    for _ in range(repeats):
        engine, session = prepare()
        statements: list[str] = []

        @event.listens_for(engine, "before_cursor_execute")
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(str(statement))

        t0 = time.perf_counter()
        result = fn(session)
        elapsed = (time.perf_counter() - t0) * 1000
        best = min(best, elapsed)
        readings.append(elapsed)
        queries = len(statements)
        assert len(result) == 20
        session.close()
        engine.dispose()
    return best, sum(readings) / len(readings), queries


def main():
    rows = []
    for name, fn in [
        ("N+1 (наивный)", n_plus_one),
        ("selectinload", with_selectinload),
        ("joinedload", with_joinedload),
    ]:
        rows.append((name, *measure(fn)))

    print("Эксперимент: 20 авторов, 100 книг, SQLite in-memory")
    print(f"{'Подход':<26}{'Лучший, мс':>12}{'Средний, мс':>13}{'SELECT-ов':>11}")
    print("-" * 62)
    for name, best, avg, queries in rows:
        print(f"{name:<26}{best:>12.3f}{avg:>13.3f}{queries:>11}")
    naive = rows[0][3]
    for name, best, avg, queries in rows[1:]:
        print(f"{name}: в {naive/queries:.0f} раз меньше запросов, "
              f"в {rows[0][2]/avg:.1f} раза быстрее по среднему времени")


if __name__ == "__main__":
    main()