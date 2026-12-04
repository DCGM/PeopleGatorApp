"""Give person life dates a Wikidata precision (#213).

Each birth and death date gains a precision on Wikidata's 0-11 scale (9 year,
10 month, 11 day), known exactly when its date is. Existing dates were stored as
full days, so they receive precision 11 and are unchanged. A death known only to
its year or month may precede a birth day within that period, so the life-date
check compares the death with the birth truncated to the death's precision.

A BEFORE INSERT OR UPDATE trigger keeps a backend from before this revision
working while a release migrates: a date written without a precision, or one
that is not its precision's period start, becomes a day, and a cleared date
clears its precision.

Downgrade drops the trigger and the precisions; dates stay at their period start. A death whose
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
# A backend from before this revision writes dates without precisions while a
# release migrates: the trigger makes such a date a day and clears the
# precision of a cleared date, so its writes keep working and stay readable.
PRECISION_FUNCTION = """CREATE OR REPLACE FUNCTION pg_demo_person_date_precision() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
        IF NEW.birth_date IS NULL THEN
            NEW.birth_date_precision := NULL;
        ELSIF NEW.birth_date_precision IS NULL OR NEW.birth_date <> date_trunc(
            CASE WHEN NEW.birth_date_precision >= 11 THEN 'day'
                 WHEN NEW.birth_date_precision = 10 THEN 'month' ELSE 'year' END,
            NEW.birth_date::timestamp)::date THEN
            NEW.birth_date_precision := 11;
        END IF;
        IF NEW.death_date IS NULL THEN
            NEW.death_date_precision := NULL;
        ELSIF NEW.death_date_precision IS NULL OR NEW.death_date <> date_trunc(
            CASE WHEN NEW.death_date_precision >= 11 THEN 'day'
                 WHEN NEW.death_date_precision = 10 THEN 'month' ELSE 'year' END,
            NEW.death_date::timestamp)::date THEN
            NEW.death_date_precision := 11;
        END IF;
        RETURN NEW;
    END $$"""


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
    op.execute(PRECISION_FUNCTION)
    op.execute(f"DROP TRIGGER IF EXISTS person_date_precision ON {TABLE}")
    op.execute(f"""CREATE TRIGGER person_date_precision BEFORE INSERT OR UPDATE ON {TABLE}
    FOR EACH ROW EXECUTE FUNCTION pg_demo_person_date_precision()""")


def downgrade():
    op.execute(f"DROP TRIGGER IF EXISTS person_date_precision ON {TABLE}")
    op.execute("DROP FUNCTION IF EXISTS pg_demo_person_date_precision()")
    op.execute(f"ALTER TABLE {TABLE} DROP CONSTRAINT IF EXISTS {LIFE_DATES}")
    op.execute(f"UPDATE {TABLE} SET death_date = birth_date WHERE death_date < birth_date")
    op.create_check_constraint(LIFE_DATES, TABLE, OLD_LIFE_DATES_CHECK)
    for name in reversed(FIELDS):
        op.drop_constraint(f"ck_{TABLE}_{name}_precision", TABLE, type_="check")
        op.drop_column(TABLE, f"{name}_precision")
