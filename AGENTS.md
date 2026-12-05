# AGENTS.md

Стек: Python 3.12, FastAPI, PostgreSQL 16, Alembic, Scrapling.
Запуск: docker compose up -d, адрес http://localhost:8080
Проверка: сценарий docs/testing.md
Структура: backend/ — код, migrations/ — миграции, docs/ — документация,
parser/ — парсеры площадок.

Правила:
- структуру базы меняют только новой миграцией, старые не правят;
- теги опубликованных образов не перезаписывают;
- папку backup и пароли в репозиторий не добавляют;
- после изменения кода проходят сценарий docs/testing.md;
- бизнес-логика в actions.py, доступ к БД в storage.py, маршруты в main.py;
- парсеры добавляются как класс в parser/ + регистрация в parser/runner.py.
