# Эксплуатация

## Развёртывание
```bash
git clone -b main https://github.com/NOVLOST/OrderParser
cd OrderParser
docker compose up -d
```
Приложение: http://localhost:8080. Миграции применяются на старте автоматически.
Обновление версии
```bash
docker compose down
git pull
docker compose build --no-cache
docker compose up -d
```
Резервная копия и восстановление
```bash
docker compose run --rm backup      # дамп в ./backup/
docker compose run --rm restore     # восстановление из последней копии
```
План восстановления после сбоя


```Markdown
| Сбой | Как заметить | Что делать | Время | Потеря данных |
|---|---|---|---|---|
| Приложение упало | `/health` не отвечает | `docker compose up -d app`; если образ сломан — `docker compose build` | 2 мин | Нет |
| Повреждена база | Ошибки SQL в логах app | `docker compose run --rm restore` | 5 мин | С момента последней копии |
| Неудачное обновление | После `up -d` страница не открывается | Вернуть прошлый тег образа в `docker-compose.yml`, `docker compose up -d`, при необходимости `restore` | 10 мин | С момента последней копии |
| Потерян сервер | Хост недоступен | Развернуть на новом хосте: `git clone` + `docker compose up -d`, затем `restore` из копии в репозитории/хранилище | 20 мин | С момента последней копии |
```
