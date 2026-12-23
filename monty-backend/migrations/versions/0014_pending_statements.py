"""finance: statements shared to the bot that are still waiting to be reviewed in the app

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-24

See PendingStatement in app/finance/models.py.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0014'
down_revision: Union[str, None] = '0013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'pending_statements',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('bank', sa.String(16), nullable=False),
        sa.Column('account', sa.String(8), nullable=False),
        sa.Column('covered_until', sa.Date(), nullable=False),
        sa.Column('telegram_file_id', sa.String(255), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('pending_statements')
