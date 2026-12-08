# ORMLab

Наглядный прототип ORM-лаборатории: SQLAlchemy, Unit of Work, проблема N+1 и сравнение стратегий загрузки связей.

Веб-часть: FastAPI + статический дашборд. Сам ORM-эксперимент выполняется на SQLite in-memory, внешняя БД не нужна.

## Запуск

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Открой:

- дашборд: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs

Если PowerShell не даёт активировать окружение:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## API

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/health` | Проверка сервера |
| POST | `/api/simulate` | Симуляция режима: `{"mode":"n1","authors":20,"books_per_author":5}` |
| GET | `/api/benchmark` | Замеры трёх стратегий: `?authors=20&books_per_author=5` |
| POST | `/api/compare` | Сравнить все три режима для N авторов |
| GET | `/api/authors` | Пример авторов и книг из ORM |
| POST | `/api/tests` | Прогнать pytest (только localhost) |

`mode` может быть `n1`, `selectin` или `joined`.

## Тесты

```powershell
python -m pytest -q
```

Ожидаемо: `10 passed` (3 старых теста ORM + 5 API-теста).

## Структура

- `app/models.py` — модели `Author`/`Book`, Unit of Work, N+1, eager loading.
- `service.py` — замеры и подготовка данных для API.
- `main.py` — FastAPI-приложение и статика.
- `static/` — CSS и JS дашборда.
- `index.html` — страница дашборда.
- `benchmark.py` — консольный бенчмарк.
- `tests/` — тесты ORM и API.

## Ссылки

- Домен: https://ormlab.site (после настройки хостинга)