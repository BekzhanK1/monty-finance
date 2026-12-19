"""mcp: OAuth clients and tokens for the read-only Claude connector

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-19

See app/mcp_server. Tokens are stored as SHA-256 hashes only.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0012'
down_revision: Union[str, None] = '0011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mcp_clients',
        sa.Column('client_id', sa.String(64), primary_key=True),
        sa.Column('info', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'mcp_tokens',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kind', sa.String(16), nullable=False),
        sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('client_id', sa.String(64), nullable=True),
        sa.Column('scopes', sa.JSON(), nullable=False),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_mcp_tokens_user_kind', 'mcp_tokens', ['user_id', 'kind'])


def downgrade() -> None:
    op.drop_index('ix_mcp_tokens_user_kind', table_name='mcp_tokens')
    op.drop_table('mcp_tokens')
    op.drop_table('mcp_clients')
