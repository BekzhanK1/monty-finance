"""wardrobe: keep the original photo and cut out the background

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-30

Existing items start as `pending`, so their photos get cut out after the deploy.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns() -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("wardrobe_items")}


def upgrade() -> None:
    # Idempotent: a legacy DB may get these columns from create_all.
    columns = _columns()
    if 'original_filename' not in columns:
        with op.batch_alter_table('wardrobe_items') as batch_op:
            batch_op.add_column(sa.Column('original_filename', sa.String(length=64), nullable=True))
        op.execute("UPDATE wardrobe_items SET original_filename = photo_filename WHERE original_filename IS NULL")
        with op.batch_alter_table('wardrobe_items') as batch_op:
            batch_op.alter_column('original_filename', existing_type=sa.String(length=64), nullable=False)
    if 'cutout_state' not in columns:
        with op.batch_alter_table('wardrobe_items') as batch_op:
            batch_op.add_column(sa.Column('cutout_state', sa.String(length=10), server_default='pending', nullable=False))
    insp = sa.inspect(op.get_bind())
    if 'ix_wardrobe_items_cutout_state' not in {i["name"] for i in insp.get_indexes("wardrobe_items")}:
        op.create_index('ix_wardrobe_items_cutout_state', 'wardrobe_items', ['cutout_state'])


def downgrade() -> None:
    op.drop_index('ix_wardrobe_items_cutout_state', table_name='wardrobe_items')
    with op.batch_alter_table('wardrobe_items') as batch_op:
        batch_op.drop_column('cutout_state')
        batch_op.drop_column('original_filename')
