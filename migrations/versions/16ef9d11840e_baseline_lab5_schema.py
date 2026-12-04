"""baseline lab5 schema

Revision ID: 16ef9d11840e
Revises: 
Create Date: 2026-12-01 13:08:05.982025

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '16ef9d11840e'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Схема пятой работы. IF NOT EXISTS — чтобы не падать на заполненной базе.
    op.execute("""
        CREATE TABLE IF NOT EXISTS sources (
            id              SERIAL PRIMARY KEY,
            name            VARCHAR(200) NOT NULL UNIQUE,
            date_last_call  TIMESTAMP
        );
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id              SERIAL PRIMARY KEY,
            where_from      VARCHAR(200) NOT NULL,
            where_to        VARCHAR(200) NOT NULL,
            cargo           VARCHAR(500) NOT NULL,
            price           INTEGER NOT NULL CHECK (price > 0),
            date            TIMESTAMP NOT NULL DEFAULT NOW(),
            source_place    INTEGER NOT NULL REFERENCES sources(id) ON DELETE RESTRICT
        );
    """)
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_orders_source_place ON orders(source_place);
    """)
    op.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id          SERIAL PRIMARY KEY,
            event_type  VARCHAR(50)  NOT NULL,
            order_id    INTEGER      NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            message     VARCHAR(255) NOT NULL,
            is_read     BOOLEAN      NOT NULL DEFAULT FALSE,
            created_at  TIMESTAMP    NOT NULL DEFAULT NOW()
        );
    """)


def downgrade() -> None:
    # Обратный ход не нужен: 0.0.6 откатывается возвратом тега 0.0.5
    pass

