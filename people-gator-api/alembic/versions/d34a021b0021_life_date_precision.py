"""Give person life dates a Wikidata precision (#213).

Each birth and death date gains a precision on Wikidata's 0-11 scale (9 year,
10 month, 11 day), known exactly when its date is. Existing dates were stored as
full days, so they receive precision 11 and are unchanged. A death known only to
its year or month may precede a birth day within that period, so the life-date
check compares the death with the birth truncated to the death's precision.

Revision d34a021b0022 adds the trigger that keeps older writers working.

Downgrade drops the precisions; dates stay at their period start. A death whose
period start precedes the birth day becomes the birth day, which lies within the
death period, so the stricter full-date check holds again.

Revision ID: d34a021b0021
Revises: d34a021b0020
"""
from alembic import op

revision = "d34a021b0021"
down_revision = "d34a021b0020"
branch_labels = None
depends_on = None

TABLE = "pg_demo_persons"
LIFE_DATES = "ck_pg_demo_persons_life_dates"
FIELDS = ("birth_date", "death_date")

# Frozen copies: later application changes must not rewrite this revision.
LIFE_DATES_CHECK = (
    "death_date IS NULL OR birth_date IS NULL OR death_date >= date_trunc("
    "CASE WHEN death_date_precision >= 11 THEN 'day'::text "
    "WHEN death_date_precision = 10 THEN 'month'::text ELSE 'year'::text END, "
    "birth_date::timestamp without time zone)"
)
OLD_LIFE_DATES_CHECK = "death_date IS NULL OR birth_date IS NULL OR death_date >= birth_date"


def _precision_check(name: str) -> str:
    return (
        f"({name} IS NULL) = ({name}_precision IS NULL)"
        f" AND {name}_precision >= 0 AND {name}_precision <= 11"
    )


def upgrade():
    # ORM bootstrap may already have created the table with these columns and
    # checks (see d34a021b0019); schema validation after migration checks them.
    for name in FIELDS:
        check = f"ck_{TABLE}_{name}_precision"
        op.execute(f"ALTER TABLE {TABLE} ADD COLUMN IF NOT EXISTS {name}_precision SMALLINT")
        op.execute(f"UPDATE {TABLE} SET {name}_precision = 11 WHERE {name} IS NOT NULL AND {name}_precision IS NULL")
        op.execute(f"ALTER TABLE {TABLE} DROP CONSTRAINT IF EXISTS {check}")
        op.create_check_constraint(check, TABLE, _precision_check(name))
    op.execute(f"ALTER TABLE {TABLE} DROP CONSTRAINT IF EXISTS {LIFE_DATES}")
    op.create_check_constraint(LIFE_DATES, TABLE, LIFE_DATES_CHECK)


def downgrade():
    op.execute(f"ALTER TABLE {TABLE} DROP CONSTRAINT IF EXISTS {LIFE_DATES}")
    op.execute(f"UPDATE {TABLE} SET death_date = birth_date WHERE death_date < birth_date")
    op.create_check_constraint(LIFE_DATES, TABLE, OLD_LIFE_DATES_CHECK)
    for name in reversed(FIELDS):
        op.drop_constraint(f"ck_{TABLE}_{name}_precision", TABLE, type_="check")
        op.drop_column(TABLE, f"{name}_precision")
