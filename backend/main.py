"""Точка входа приложения OrderParser.

Здесь только маршруты и рендеринг шаблонов.
Бизнес-логика — в actions.py, работа с БД — в storage.py.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import asyncio
from parser.runner import parse_and_save_orders
from storage import get_source, load_sources
from dataclasses import asdict

from actions import (
    check_source_access,
    create_order,
    get_order_card,
    list_orders,
    list_sources,
    run_parsing_for_source,
)

from storage import (
    run_migrations, seed_sources,
    load_unread_notifications,
    count_unread_notifications,
    mark_notification_read,
)


# ---------- приложение и шаблоны ----------

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="OrderParser", version="0.0.7",debug=True)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# ---------- старт приложения ----------
@app.on_event("startup")
async def on_startup() -> None:
    run_migrations()      # alembic upgrade head (с ретраями)
    seed_sources()
    
    # Запускаем фоновую задачу парсинга
    asyncio.create_task(background_parser_task())


# ---------- главная ----------

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "version": "0.0.7",
        },
    )


# ---------- просмотр списка ----------

@app.get("/orders", response_class=HTMLResponse)
def orders_list(request: Request, source: str | None = None):
    """Список заказов. Параметр source — id площадки из строки фильтра."""
    source_id: int | None = None
    if source:
        try:
            source_id = int(source)
        except ValueError:
            source_id = None
    
    orders = list_orders(source_id=source_id)
    sources = list_sources()
    
   
    sources_dicts = []
    for s in sources:
        d = asdict(s)
        d.pop("date_last_call", None)  # удаляем datetime-поле
        sources_dicts.append(d)
    
    return templates.TemplateResponse(
        "orders.html",
        {
            "request": request,
            "orders": orders,
            "sources": sources_dicts,  # ← передаём словари, а не объекты
            "selected_source": source_id,
            "version": "0.0.7",
        },
    )

# ---------- форма создания (GET) ----------

@app.get("/orders/new", response_class=HTMLResponse)
def order_new_form(request: Request):
    return templates.TemplateResponse(
        "order_form.html",
        {
            "request": request,
            "sources": list_sources(),
            "form": {},
            "error": "",
            "version": "0.0.7",
        },
    )


# ---------- форма создания (POST) ----------

@app.post("/orders/new", response_class=HTMLResponse)
def order_new_submit(
    request: Request,
    where_from: str = Form(""),
    where_to: str = Form(""),
    cargo: str = Form(""),
    price: str = Form(""),
    source_place: str = Form(""),
    priority: str = Form("3"),
):
    result = create_order(
        where_from=where_from,
        where_to=where_to,
        cargo=cargo,
        price=price,
        source_place=source_place,
         priority=priority,
    )

    if not result.ok:
        # Возвращаем форму с тем же вводом и текстом ошибки.
        return templates.TemplateResponse(
            "order_form.html",
            {
                "request": request,
                "sources": list_sources(),
                "form": {
                    "where_from": where_from,
                    "where_to": where_to,
                    "cargo": cargo,
                    "price": price,
                    "source_place": source_place,
                    "priority": priority,  
                },
                "error": result.message,
                "version": "0.0.7",
            },
            status_code=400,
        )

    # После успеха — на список, чтобы новая запись была видна.
    return RedirectResponse(url="/orders", status_code=303)


# ---------- карточка одной записи ----------

@app.get("/orders/{order_id}", response_class=HTMLResponse)
def order_detail(request: Request, order_id: int):
    result = get_order_card(order_id)
    if not result.ok:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Заказ не найден",
                "message": result.message,
                "version": "0.0.7",
            },
            status_code=404,
        )

    return templates.TemplateResponse(
        "order_detail.html",
        {
            "request": request,
            "order": result.payload,
            "version": "0.0.7",
        },
    )


# ---------- проверка доступа к площадке (ошибочный сценарий) ----------

@app.get("/sources/{source_place}/check", response_class=HTMLResponse)
def source_check(request: Request, source_place: str):
    result = check_source_access(source_place)
    if not result.ok:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "title": "Площадка недоступна",
                "message": result.message,
                "version": "0.0.7",
            },
            status_code=403,
        )

    source = result.payload
    return RedirectResponse(url=f"/orders?source={source.id}", status_code=303)


# ---------- явная страница ошибки ----------

@app.get("/error", response_class=HTMLResponse)
def error_page(request: Request, reason: str = ""):
    message = reason or "Запрошенное действие не может быть выполнено."
    return templates.TemplateResponse(
        "error.html",
        {
            "request": request,
            "title": "Отказ системы",
            "message": message,
            "version": "0.0.7",
        },
    )


@app.get("/api/notifications")
def api_notifications():
    items = load_unread_notifications(limit=10)
    return {
        "unread": count_unread_notifications(),
        "items": [
            {
                "id":         n.id,
                "message":    n.message,
                "order_id":   n.order_id,
                "created_at": n.created_at.strftime("%d.%m.%Y %H:%M"),
            }
            for n in items
        ],
    }


@app.post("/api/notifications/{notification_id}/read")
def api_mark_read(notification_id: int):
    mark_notification_read(notification_id)
    return {"ok": True, "unread": count_unread_notifications()}

async def background_parser_task():
    """Фоновая задача: автоматический парсинг каждые 15 минут."""
    while True:
        await asyncio.sleep(900)  # 15 минут (900 секунд)
        
        sources = load_sources()
        pv24_source = next((s for s in sources if s.name == "Perevozka24"), None)
        
        if pv24_source:
            await parse_and_save_orders(pv24_source.id)
        else:
            logger.warning("Площадка Perevozka24 не найдена в БД. Фоновый парсинг пропущен.")
            
# ---------- запуск парсинга ----------
@app.post("/api/parse/{source_id}")
async def api_parse_source(source_id: int):
    """Запуск парсинга для указанной площадки."""
    result = await run_parsing_for_source(source_id)
    if not result.ok:
        return {"ok": False, "message": result.message}
    return {"ok": True, "message": result.payload["message"]}

# ---------- health-check ----------

@app.get("/health")
def health():
    return {"status": "ok", "version": "0.0.7"}
