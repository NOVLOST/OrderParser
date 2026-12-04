"""add order priority

Revision ID: a1290634419f
Revises: 16ef9d11840e
Create Date: 2026-12-03 10:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1290634419f'  # <--- ЗДЕСЬ ДОЛЖЕН БЫТЬ ХЭШ, А НЕ ТОЧКИ
down_revision: Union[str, Sequence[str], None] = '16ef9d11840e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Добавляем колонку priority со значением по умолчанию 3
    op.execute("""
        ALTER TABLE orders 
        ADD COLUMN IF NOT EXISTS priority INTEGER NOT NULL DEFAULT 3;
    """)

def downgrade() -> None:
    op.execute("ALTER TABLE orders DROP COLUMN IF EXISTS priority;")
