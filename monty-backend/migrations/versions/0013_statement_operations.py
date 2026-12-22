"""finance: reviewed bank statement lines, so overlapping statements import once

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-22

See StatementOperation and StatementAccount in app/finance/models.py.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0013'
down_revision: Union[str, None] = '0012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'statement_operations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('bank', sa.String(16), nullable=False),
        sa.Column('account', sa.String(8), nullable=False),
        sa.Column('op_date', sa.Date(), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False),
        sa.Column('kind', sa.String(64), nullable=False),
        sa.Column('details', sa.String(255), nullable=False),
        sa.Column('ordinal', sa.Integer(), nullable=False),
        sa.Column('skipped', sa.Boolean(), nullable=False),
        sa.Column('transaction_id', sa.String(36), sa.ForeignKey('transactions.id', ondelete='SET NULL'), nullable=True),
        sa.UniqueConstraint('bank', 'account', 'op_date', 'amount', 'kind', 'details', 'ordinal', name='uq_statement_operation'),
    )
    op.create_index('ix_statement_operations_details', 'statement_operations', ['details'])

    op.create_table(
        'statement_accounts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('bank', sa.String(16), nullable=False),
        sa.Column('account', sa.String(8), nullable=False),
        sa.Column('covered_until', sa.Date(), nullable=False),
        sa.UniqueConstraint('user_id', 'bank', 'account', name='uq_statement_account'),
    )


def downgrade() -> None:
    op.drop_table('statement_accounts')
    op.drop_index('ix_statement_operations_details', table_name='statement_operations')
    op.drop_table('statement_operations')
