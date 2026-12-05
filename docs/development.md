
```markdown
# Разработка

## Запуск для разработки
```bash
docker compose up -d db
docker compose exec app alembic upgrade head
```
Сборка образа
```bash
docker buildx build --platform linux/amd64 -t ixtis/orderparser:0.0.7 --load .
```
Структура
```markdown
backend/  main.py (маршруты), actions.py (логика), storage.py (БД)
parser/   base.py, perevozka24.py, runner.py
migrations/  Alembic
templates/   Jinja2
docs/        документация
```



Правила
```markdown
 *   Ветки: main стабильная, работа в lab7 и feature/*.
 *   Коммиты: type: описание (feat/fix/docs/chore).
 *   PR проверяют по docs/testing.md.
 *   Схему базы — только новой миграцией: alembic revision --autogenerate -m "...".
 *   Об ошибках — в Issues репозитория.
```

Блок запуска
```
Репозиторий: https://github.com/NOVLOST/OrderParser
Ветка: lab7
Pull Request: https://github.com/NOVLOST/OrderParser/pull/7
Образ: ixtis/orderparser:0.0.7
Адрес: http://localhost:8080
git clone -b lab7 https://github.com/NOVLOST/OrderParser
cd OrderParser
docker compose up -d
```

Публикация образа:
```bash
docker buildx build --platform linux/amd64 -t ixtis/orderparser:0.0.7 --push .
```
