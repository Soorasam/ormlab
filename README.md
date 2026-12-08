# Тема 9. ORM в Python: SQLAlchemy и объектно-реляционное отображение

**Докладчик:** Давыдов Тимур Сергеевич, группа М-ФИИТ-26  
**Роль по курсу:** докладчик (оппонент — Кычкин, защитник — Гриц)

## Содержание проекта

- `app/models.py` — модели `Author`/`Book`, связи, Unit of Work (`fill`), запросы `n_plus_one`, `with_selectinload`, `with_joinedload`, агрегат `count_books`.
- `benchmark.py` — эксперимент: 20 авторов, 100 книг, SQLite in-memory; сравнение числа SELECT-запросов и времени.
- `tests/test_orm.py` — тесты Unit of Work, сравнения N+1 vs eager loading, агрегата в БД.
- `Теория_ORM_Давыдов.docx`, `Презентация_ORM_Давыдов.pptx` — материалы для выступления.

## Запуск

```bash
pip install -r requirements.txt
python benchmark.py
python -m pytest -q
```

## Ключевые выводы

- N+1: 1 запрос на авторов + N запросов на книги — плохо масштабируется.
- `selectinload`: 2 запроса (авторы + книги через `IN`) — обычно лучший выбор для one-to-many.
- `joinedload`: 1 JOIN-запрос, но дублирует строки родителя; полезен в других профилях нагрузки.
- Unit of Work в SQLAlchemy: изменения накапливаются в `Session` и фиксируются одной транзакцией `commit()`.