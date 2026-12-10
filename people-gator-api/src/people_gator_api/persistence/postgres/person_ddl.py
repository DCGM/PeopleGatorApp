"""Every person entity has its pg_demo_persons subtype row (#123).

The ORM writes both rows for people it creates. Writers that insert only the
entity row (an older backend serving while a release migrates, or raw SQL)
get the subtype row from a deferred trigger at commit, so no person becomes
unreadable. The function skips an entity deleted later in the same
transaction and rows the ORM already wrote.
"""

PERSON_FUNCTION = """CREATE OR REPLACE FUNCTION pg_demo_ensure_person() RETURNS trigger
    LANGUAGE plpgsql AS $$ BEGIN
        INSERT INTO pg_demo_persons (entity_id)
        SELECT e.id FROM pg_demo_entities e WHERE e.id = NEW.id AND e.kind = 'person'
        ON CONFLICT (entity_id) DO NOTHING;
        RETURN NULL;
    END $$"""

PERSON_TRIGGER = "ensure_person"

PERSON_DDL = (
    PERSON_FUNCTION,
    # Constraint triggers have no CREATE OR REPLACE; recreate idempotently.
    f"DROP TRIGGER IF EXISTS {PERSON_TRIGGER} ON pg_demo_entities",
    f"""CREATE CONSTRAINT TRIGGER {PERSON_TRIGGER} AFTER INSERT ON pg_demo_entities
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW
    EXECUTE FUNCTION pg_demo_ensure_person()""",
)

# Fills subtype rows for people stored before the table or trigger existed.
PERSON_BACKFILL = """INSERT INTO pg_demo_persons (entity_id)
    SELECT id FROM pg_demo_entities WHERE kind = 'person'
    ON CONFLICT (entity_id) DO NOTHING"""


# Life-date precision (#213). A backend from before #213, still serving while a
# release migrates, writes dates without their precision. Before each person
# row write, a date without a precision, or one that is not the start of its
# precision's period (only such a writer stores 1868-05-03 at year precision),
# becomes a day; a cleared date clears its precision. Current writers always
# store the period start with its precision, which this leaves unchanged.
LIFE_DATE_PRECISION_FUNCTION = """CREATE OR REPLACE FUNCTION pg_demo_person_date_precision() RETURNS trigger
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

LIFE_DATE_PRECISION_TRIGGER = "person_date_precision"

LIFE_DATE_PRECISION_DDL = (
    LIFE_DATE_PRECISION_FUNCTION,
    f"DROP TRIGGER IF EXISTS {LIFE_DATE_PRECISION_TRIGGER} ON pg_demo_persons",
    f"""CREATE TRIGGER {LIFE_DATE_PRECISION_TRIGGER} BEFORE INSERT OR UPDATE ON pg_demo_persons
    FOR EACH ROW EXECUTE FUNCTION pg_demo_person_date_precision()""",
)
