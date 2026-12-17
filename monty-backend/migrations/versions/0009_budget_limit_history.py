"""finance: index monthly_budgets by (category_id, period) for limit history lookups

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-17

Limits are now read "latest row dated on or before the period end" per category
(app/finance/services/budget_limits.py). No data change: existing rows keep their dates.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX = 'ix_monthly_budgets_category_period'


def upgrade() -> None:
    # Idempotent: a legacy DB may get this index from create_all.
    indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes('monthly_budgets')}
    if INDEX not in indexes:
        op.create_index(INDEX, 'monthly_budgets', ['category_id', 'period'])


def downgrade() -> None:
    op.drop_index(INDEX, table_name='monthly_budgets')
