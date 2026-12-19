"""finance: the "family budget" setting becomes the expected income per period

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-19

`total_budget` was shown but never used in any calculation; the plan was always the sum of
BASE + COMFORT limits. The number people typed there is their expected income, so it is kept
under the key that says so (app/finance/services/settings_service.py).
"""
from typing import Sequence, Union

from alembic import op


revision: str = '0011'
down_revision: Union[str, None] = '0010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "UPDATE settings SET key = 'expected_income' WHERE key = 'total_budget' "
        "AND NOT EXISTS (SELECT 1 FROM settings WHERE key = 'expected_income')"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE settings SET key = 'total_budget' WHERE key = 'expected_income' "
        "AND NOT EXISTS (SELECT 1 FROM settings WHERE key = 'total_budget')"
    )
