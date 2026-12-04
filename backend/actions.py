"""Бизнес-логика приложения."""
from __future__ import annotations  # ✅ ИСПРАВЛЕНО
from dataclasses import dataclass
from typing import Optional
from storage import (
    Order, Source, add_order as _add_order, get_order, get_source, load_orders, load_sources, touch_source_call,
)

@dataclass
class ActionResult:
    ok: bool
    payload: object = None
    message: str = ""

    @classmethod
    def success(cls, payload: object = None) -> "ActionResult":
        return cls(ok=True, payload=payload)

    @classmethod
    def failure(cls, message: str) -> "ActionResult":
        return cls(ok=False, message=message)

def list_sources() -> list[Source]:
    return load_sources()

def create_order(*, where_from: str, where_to: str, cargo: str, price: str | int, source_place: str | int, priority: str | int = "3", external_id: str = "") -> ActionResult:
    where_from = (where_from or "").strip()
    where_to = (where_to or "").strip()
    cargo = (cargo or "").strip()
    
    if not where_from or not where_to:
        return ActionResult.failure("Не указаны пункты отправления или назначения.")
    if not cargo:
        return ActionResult.failure("Не указано, какой груз везём.")
        
    try:
        price_value = int(str(price).strip())
    except (TypeError, ValueError):
        return ActionResult.failure("Цена должна быть целым числом, например 45000.")
        
    if price_value < 0:
        return ActionResult.failure("Цена не может быть отрицательной.")
    if price_value > 10_000_000:
        return ActionResult.failure("Слишком большая цена — проверьте ввод.")
        
    try:
        source_id = int(str(source_place).strip())
    except (TypeError, ValueError):
        return ActionResult.failure("Не выбрана площадка. Выберите одну из списка.")
        
    source = get_source(source_id)
    if source is None:
        return ActionResult.failure(f"Площадка с id={source_id} не найдена в справочнике.")
        
    try:
        priority_value = int(priority)
        if priority_value < 1 or priority_value > 5:
            priority_value = 3
    except (TypeError, ValueError):
        priority_value = 3
        
    try:
        order = _add_order(
            where_from=where_from,
            where_to=where_to,
            cargo=cargo,
            price=price_value,
            source_place=source_id,
            priority=priority_value,
            external_id=external_id,  # ✅ ПЕРЕДАЁМ external_id
        )
    except ValueError as exc:
        return ActionResult.failure(str(exc))
    except RuntimeError as exc:
        return ActionResult.failure(f"Не удалось сохранить заказ: {exc}")
        
    return ActionResult.success(order)

def list_orders(source_id: Optional[int] = None) -> list[Order]:
    return load_orders(source_id=source_id)

def get_order_card(order_id: int) -> ActionResult:
    if order_id <= 0:
        return ActionResult.failure("Некорректный номер заказа.")
    order = get_order(order_id)
    if order is None:
        return ActionResult.failure(f"Заказ №{order_id} не найден.")
    return ActionResult.success(order)

def check_source_access(source_place: str | int) -> ActionResult:
    try:
        source_id = int(str(source_place).strip())
    except (TypeError, ValueError):
        return ActionResult.failure("Площадка не указана.")
        
    source = get_source(source_id)
    if source is None:
        available = ", ".join(s.name for s in load_sources())
        return ActionResult.failure(f"Площадка с id={source_id} ещё не подключена. Доступные: {available}.")
        
    touch_source_call(source_id)
    return ActionResult.success(source)

async def run_parsing_for_source(source_id: int) -> ActionResult:
    source = get_source(source_id)
    if source is None:
        return ActionResult.failure(f"Площадка с id={source_id} не найдена.")
    if source.name != "Perevozka24":
        return ActionResult.failure(f"Парсинг для '{source.name}' пока не реализован.")
    
    try:
        from parser.runner import parse_and_save_orders
    except ImportError:
        return ActionResult.failure("Модуль парсинга не найден.")
    
    import asyncio
    asyncio.create_task(parse_and_save_orders(source_id))
    return ActionResult.success({"message": f"Парсинг для '{source.name}' запущен в фоновом режиме."})