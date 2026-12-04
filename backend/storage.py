"""Слой работы с данными — PostgreSQL."""
from __future__ import annotations  # ✅ ИСПРАВЛЕНО
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Iterator, Optional

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv("DATABASE_URL", "postgres://app:app@db:5432/app")

DEFAULT_SOURCES = [
    "Ручной ввод",
    "Avito",
    "ATI.SU",
    "Della",
    "Perevozka24",
]

@dataclass
class Source:
    id: int
    name: str
    date_last_call: Optional[datetime] = None

@dataclass
class Order:
    id: int
    where_from: str
    where_to: str
    cargo: str
    price: int
    date: datetime
    source_place: int
    source_name: Optional[str] = None
    priority: int = 3
    external_id: str = ""  # ✅ ИСПРАВЛЕНО: пустая строка вместо пробела

@dataclass
class Notification:
    id: int
    event_type: str
    order_id: int
    message: str
    is_read: bool
    created_at: datetime

@contextmanager
def _connect() -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
    try:
        yield conn
    finally:
        conn.close()

def _connect_with_retry(max_attempts: int = 15, delay: float = 2.0) -> psycopg.Connection:
    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return psycopg.connect(DATABASE_URL, row_factory=dict_row)
        except psycopg.OperationalError as exc:
            last_error = exc
            print(f"[storage] БД не готова ({attempt}/{max_attempts}): {exc}")
            time.sleep(delay)
    raise RuntimeError(f"Не удалось подключиться к БД за {max_attempts} попыток") from last_error

def init_schema() -> None:
    conn = _connect_with_retry()
    try:
        with conn.cursor() as cur:
            for name in DEFAULT_SOURCES:
                cur.execute("INSERT INTO sources (name) VALUES (%s) ON CONFLICT (name) DO NOTHING;", (name,))
        conn.commit()
    finally:
        conn.close()

def seed_sources() -> None:
    init_schema()

def load_sources() -> list[Source]:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, name, date_last_call FROM sources ORDER BY id;")
        return [Source(**row) for row in cur.fetchall()]

def get_source(source_id: int) -> Optional[Source]:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, name, date_last_call FROM sources WHERE id = %s;", (source_id,))
        row = cur.fetchone()
    return Source(**row) if row else None

def touch_source_call(source_id: int) -> None:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("UPDATE sources SET date_last_call = NOW() WHERE id = %s;", (source_id,))
        conn.commit()

def load_orders(source_id: Optional[int] = None) -> list[Order]:
    sql = """
        SELECT o.id, o.where_from, o.where_to, o.cargo, o.price, o.date, 
               o.source_place, o.priority, o.external_id, s.name AS source_name
        FROM orders o
        JOIN sources s ON s.id = o.source_place
    """
    params: tuple = ()
    if source_id is not None:
        sql += " WHERE o.source_place = %s"
        params = (source_id,)
    sql += " ORDER BY o.id DESC;"

    with _connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return [Order(**row) for row in cur.fetchall()]

def get_order(order_id: int) -> Optional[Order]:
    sql = """
        SELECT o.id, o.where_from, o.where_to, o.cargo, o.price, o.date, 
               o.source_place, o.priority, o.external_id, s.name AS source_name
        FROM orders o
        JOIN sources s ON s.id = o.source_place
        WHERE o.id = %s;
    """
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(sql, (order_id,))
        row = cur.fetchone()
    return Order(**row) if row else None

def add_order(*, where_from: str, where_to: str, cargo: str, price: int, source_place: int, priority: int = 3, external_id: str = "") -> Order:
    if not where_from or not where_to:
        raise ValueError("Пункты отправления и назначения обязательны")
    if price < 0:
        raise ValueError("Цена не может быть отрицательной")

    sql = """
        INSERT INTO orders (where_from, where_to, cargo, price, source_place, priority, external_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id, where_from, where_to, cargo, price, date, source_place, priority, external_id;
    """
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(sql, (where_from.strip(), where_to.strip(), cargo.strip(), int(price), source_place, int(priority), external_id))
        row = cur.fetchone()
        conn.commit()

    order = Order(**row)
    source = get_source(order.source_place)
    if source:
        order.source_name = source.name

    add_notification(event_type="order_created", order_id=order.id, message=f"Заказ №{order.id} «{order.where_from} → {order.where_to}» создан")
    return order

def run_migrations(max_attempts: int = 15, delay: float = 2.0) -> None:
    from alembic import command
    from alembic.config import Config
    cfg = Config("alembic.ini")
    url = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
    cfg.set_main_option("sqlalchemy.url", url)
    
    for attempt in range(1, max_attempts + 1):
        try:
            command.upgrade(cfg, "head")
            print("[storage] Миграции применены")
            return
        except Exception as exc:
            print(f"[storage] Миграции: попытка {attempt}/{max_attempts}: {exc}")
            time.sleep(delay)
    raise RuntimeError("Не удалось применить миграции")

def add_notification(*, event_type: str, order_id: int, message: str) -> Notification:
    sql = """
        INSERT INTO notifications (event_type, order_id, message)
        VALUES (%s, %s, %s)
        RETURNING id, event_type, order_id, message, is_read, created_at;
    """
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(sql, (event_type, order_id, message))
        row = cur.fetchone()
        conn.commit()
    return Notification(**row)

def load_unread_notifications(limit: int = 10) -> list[Notification]:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, event_type, order_id, message, is_read, created_at FROM notifications WHERE is_read = FALSE ORDER BY created_at DESC LIMIT %s;", (limit,))
        return [Notification(**row) for row in cur.fetchall()]

def count_unread_notifications() -> int:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c FROM notifications WHERE is_read = FALSE;")
        return int(cur.fetchone()["c"])

def mark_notification_read(notification_id: int) -> None:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("UPDATE notifications SET is_read = TRUE WHERE id = %s;", (notification_id,))
        conn.commit()