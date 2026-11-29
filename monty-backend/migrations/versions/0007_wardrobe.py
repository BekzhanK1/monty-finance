"""wardrobe: items, outfits, outfit items

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-29
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0007'
down_revision: Union[str, None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _owned_columns() -> list[sa.Column]:
    return [
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('household_id', sa.Integer(), nullable=False),
        sa.Column('owner_user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
    ]


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    ]


def _owned_indexes(table: str) -> None:
    op.create_index(f'ix_{table}_household_id', table, ['household_id'])
    op.create_index(f'ix_{table}_owner_user_id', table, ['owner_user_id'])
    op.create_index(f'ix_{table}_owner_created', table, ['household_id', 'owner_user_id', 'created_at'])


def upgrade() -> None:
    # Idempotent: a legacy DB gets these tables from create_all before being stamped.
    insp = sa.inspect(op.get_bind())
    if not insp.has_table('wardrobe_items'):
        op.create_table(
            'wardrobe_items',
            *_owned_columns(),
            sa.Column('photo_filename', sa.String(length=64), nullable=False),
            sa.Column('name', sa.String(length=100), nullable=True),
            sa.Column('category', sa.String(length=20), nullable=False),
            sa.Column('color', sa.String(length=20), nullable=True),
            sa.Column('seasons', sa.JSON(), nullable=False),
            sa.Column('brand', sa.String(length=60), nullable=True),
            *_timestamps(),
            sa.PrimaryKeyConstraint('id'),
        )
        _owned_indexes('wardrobe_items')
    if not insp.has_table('wardrobe_outfits'):
        op.create_table(
            'wardrobe_outfits',
            *_owned_columns(),
            sa.Column('name', sa.String(length=100), nullable=False),
            *_timestamps(),
            sa.PrimaryKeyConstraint('id'),
        )
        _owned_indexes('wardrobe_outfits')
    if not insp.has_table('wardrobe_outfit_items'):
        op.create_table(
            'wardrobe_outfit_items',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('outfit_id', sa.Integer(),
                      sa.ForeignKey('wardrobe_outfits.id', ondelete='CASCADE'), nullable=False),
            sa.Column('item_id', sa.Integer(),
                      sa.ForeignKey('wardrobe_items.id', ondelete='CASCADE'), nullable=False),
            sa.Column('position', sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('outfit_id', 'item_id', name='uq_wardrobe_outfit_item'),
        )
        op.create_index('ix_wardrobe_outfit_items_outfit_id', 'wardrobe_outfit_items', ['outfit_id'])
        op.create_index('ix_wardrobe_outfit_items_item_id', 'wardrobe_outfit_items', ['item_id'])


def downgrade() -> None:
    op.drop_table('wardrobe_outfit_items')
    op.drop_table('wardrobe_outfits')
    op.drop_table('wardrobe_items')
