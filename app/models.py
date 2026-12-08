# -*- coding: utf-8 -*-
"""Демонстрация ORM: модели, связи, запросы, Unit of Work и проблема N+1."""
from __future__ import annotations

from sqlalchemy import create_engine, ForeignKey, Integer, String, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session, selectinload, joinedload


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    books: Mapped[list[Book]] = relationship(back_populates="author")


class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    year: Mapped[int] = mapped_column(Integer)
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"))
    author: Mapped[Author] = relationship(back_populates="books")


def make_engine():
    return create_engine("sqlite:///:memory:", echo=False)


def fill(session: Session, authors: int = 20, books_per_author: int = 5) -> None:
    """Заполняем базу в одной транзакции — это и есть Unit of Work."""
    for i in range(authors):
        author = Author(name=f"Author {i}")
        author.books = [
            Book(title=f"Book {i}-{j}", year=2000 + j)
            for j in range(books_per_author)
        ]
        session.add(author)
    session.commit()


def n_plus_one(session: Session) -> list[tuple[str, int]]:
    """Наивный вариант: 1 запрос на авторов + N запросов на книги каждого."""
    result = []
    for author in session.scalars(select(Author)):
        # обращение к author.books инициирует отдельный SQL-запрос
        result.append((author.name, len(author.books)))
    return result


def with_selectinload(session: Session) -> list[tuple[str, int]]:
    """Один запрос на авторов + один запрос на все книги (:in)."""
    authors = session.scalars(select(Author).options(selectinload(Author.books))).all()
    return [(a.name, len(a.books)) for a in authors]


def with_joinedload(session: Session) -> list[tuple[str, int]]:
    """Один JOIN-запрос, но строки авторов дублируются."""
    authors = session.scalars(select(Author).options(joinedload(Author.books))).unique().all()
    return [(a.name, len(a.books)) for a in authors]


def count_books(session: Session) -> int:
    """Агрегат на стороне БД — самый дешёвый способ посчитать книги."""
    return session.scalar(select(func.count(Book.id))) or 0