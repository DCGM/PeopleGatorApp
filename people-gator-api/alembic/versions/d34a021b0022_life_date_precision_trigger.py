"""Keep backends unaware of life-date precision working while a release migrates (#213).

A backend from before d34a021b0021 writes person dates without precisions, which
that revision's checks reject. A BEFORE INSERT OR UPDATE trigger makes a date
written without a precision, or one that is not its precision's period start,
a day, and clears the precision of a cleared date. Current writers always store
the period start with its precision, which the trigger leaves unchanged.

A separate revision so stores already at d34a021b0021, such as retained
previews, receive it. Downgrade drops the trigger and its function.

Revision ID: d34a021b0022
Revises: d34a021b0021
"""
from alembic import op

revision = "d34a021b0022"
down_revision = "d34a021b0021"
branch_labels = None
depends_on = None

TABLE = "pg_demo_persons"
TRIGGER = "person_date_precision"

# Frozen copy: later application changes must not rewrite this revision.
FUNCTION = """CREATE OR REPLACE FUNCTION pg_demo_person_date_precision() RETURNS trigger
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


def upgrade():
    op.execute(FUNCTION)
    op.execute(f"DROP TRIGGER IF EXISTS {TRIGGER} ON {TABLE}")
    op.execute(f"""CREATE TRIGGER {TRIGGER} BEFORE INSERT OR UPDATE ON {TABLE}
    FOR EACH ROW EXECUTE FUNCTION pg_demo_person_date_precision()""")


def downgrade():
    op.execute(f"DROP TRIGGER IF EXISTS {TRIGGER} ON {TABLE}")
    op.execute("DROP FUNCTION IF EXISTS pg_demo_person_date_precision()")
