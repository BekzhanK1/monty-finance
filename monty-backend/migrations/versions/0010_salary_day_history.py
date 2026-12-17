"""finance: keep salary day history so a new salary day never re-cuts past periods

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-17

The single `settings.salary_day` value becomes the base row (in force for all history).
Earlier changes were overwritten in place, so they can't be recovered.
"""
from datetime import date
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0010'
down_revision: Union[str, None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE = 'finance_salary_day_changes'
# Must match app/finance/services/salary_schedule.BASE_DATE and DEFAULT_SALARY_DAY.
BASE_DATE = date(1970, 1, 1)
DEFAULT_SALARY_DAY = 1
HOUSEHOLD_ID = 1

changes = sa.table(
    TABLE,
    sa.column('id', sa.Integer()),
    sa.column('household_id', sa.Integer()),
    sa.column('changed_on', sa.Date()),
    sa.column('starts_on', sa.Date()),
    sa.column('salary_day', sa.Integer()),
)
settings = sa.table('settings', sa.column('key', sa.String()), sa.column('value', sa.String()))


def _stored_salary_day(bind) -> int:
    value = bind.execute(sa.select(settings.c.value).where(settings.c.key == 'salary_day')).scalar()
    try:
        day = int(value)
    except (TypeError, ValueError):
        return DEFAULT_SALARY_DAY
    return day if 1 <= day <= 31 else DEFAULT_SALARY_DAY


def _create_table(insp) -> None:
    if TABLE not in insp.get_table_names():
        op.create_table(
            TABLE,
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('household_id', sa.Integer(), server_default=str(HOUSEHOLD_ID), nullable=False),
            sa.Column('changed_on', sa.Date(), nullable=False),
            sa.Column('starts_on', sa.Date(), nullable=False),
            sa.Column('salary_day', sa.Integer(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )
    indexes = {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(TABLE)}
    for column in ('household_id', 'starts_on'):
        name = f'ix_{TABLE}_{column}'
        if name not in indexes:
            op.create_index(name, TABLE, [column])


def upgrade() -> None:
    # Idempotent: a legacy DB may get the table from create_all.
    bind = op.get_bind()
    _create_table(sa.inspect(bind))
    if bind.execute(sa.select(sa.func.count()).select_from(changes)).scalar():
        return
    bind.execute(changes.insert().values(
        household_id=HOUSEHOLD_ID, changed_on=BASE_DATE, starts_on=BASE_DATE, salary_day=_stored_salary_day(bind),
    ))
    bind.execute(settings.delete().where(settings.c.key == 'salary_day'))


def downgrade() -> None:
    bind = op.get_bind()
    latest = bind.execute(
        sa.select(changes.c.salary_day).order_by(changes.c.starts_on.desc(), changes.c.id.desc()).limit(1)
    ).scalar()
    if latest is not None:
        bind.execute(settings.delete().where(settings.c.key == 'salary_day'))
        bind.execute(settings.insert().values(key='salary_day', value=str(latest)))
    op.drop_index(f'ix_{TABLE}_starts_on', table_name=TABLE)
    op.drop_index(f'ix_{TABLE}_household_id', table_name=TABLE)
    op.drop_table(TABLE)
