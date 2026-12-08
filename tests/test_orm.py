# -*- coding: utf-8 -*-
"""Тесты по ORM: Unit of Work, связи и N+1."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, event, select
from sqlalchemy import event as sa_event
from sqlalchemy.orm import Session

from app.models import (
    Base, Author, Book, fill,
    n_plus_one, with_selectinload, with_joinedload, count_books,
)


def session_with_data():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session = Session(engine)
    fill(session, authors=3, books_per_author=2)
    return engine, session


def test_unit_of_work_saves_graph():
    engine, session = session_with_data()
    authors = session.scalars(select(Author)).all()
    assert len(authors) == 3
    assert all(len(a.books) == 2 for a in authors)
    assert {b.title for a in authors for b in a.books} == {
        "Book 0-0", "Book 0-1", "Book 1-0", "Book 1-1", "Book 2-0", "Book 2-1",
    }
    session.close()


def test_n_plus_one_does_more_queries():
    engine, session = session_with_data()
    counts = {}
    for name, fn in [
        ("n_plus_one", n_plus_one),
        ("selectinload", with_selectinload),
        ("joinedload", with_joinedload),
    ]:
        statements: list[str] = []

        @event.listens_for(engine, "before_cursor_execute")
        def record(conn, cursor, statement, parameters, context, executemany):
            statements.append(str(statement))

        fn(session)
        counts[name] = len(statements)
        sa_event.remove(engine, "before_cursor_execute", record)
    assert counts["n_plus_one"] > counts["selectinload"]
    assert counts["selectinload"] >= counts["joinedload"]
    session.close()


def test_count_is_done_in_database():
    engine, session = session_with_data()
    assert count_books(session) == 6
    session.close()