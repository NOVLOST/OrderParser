# models.py
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    where_from = Column(String, nullable=False)
    where_to = Column(String, nullable=False)
    cargo = Column(String, nullable=False)
    price = Column(Integer, nullable=False)
    date = Column(DateTime, default=datetime.utcnow)
    source_place = Column(Integer, ForeignKey("sources.id"), nullable=False)
    priority = Column(Integer, default=3)
    external_id = Column(String, nullable=True, index=True)  # <-- Новое поле

class Source(Base):
    __tablename__ = "sources"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    date_last_call = Column(DateTime, nullable=True)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)
    order_id = Column(Integer, nullable=False)
    message = Column(String, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)