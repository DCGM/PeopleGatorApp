"""Person life dates with a Wikidata precision derived from their format (#213)."""
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
import pytest_asyncio
from alembic import command
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from people_gator_api.persistence.contracts import InvalidPersonFieldsError
from people_gator_api.persistence.postgres import postgres_database
from people_gator_api.persistence.postgres.schema import migration_config, validate_schema
from people_gator_api.schemas.entities import (
    PersonCreateRequest,
    PersonListFilter,
    PersonListRequest,
    PersonMergeBatchRequest,
    PersonPatchRequest,
    PersonResponse,
)
from people_gator_api.schemas.life_dates import (
    death_precedes_birth,
    format_life_date,
    parse_life_date,
    period_start,
)
from people_gator_api.schemas.users import UserCreateRequest
from people_gator_api.services.auth_service import AuthContext


@pytest.mark.parametrize(("value", "start", "precision"), [
    ("1890", date(1890, 1, 1), 9),
    ("1890-05", date(1890, 5, 1), 10),
    ("1890-05-03", date(1890, 5, 3), 11),
    ("0001", date(1, 1, 1), 9),
    (date(1890, 5, 3), date(1890, 5, 3), 11),
])
def test_format_sets_precision_and_period_start(value, start, precision) -> None:
    assert parse_life_date(value) == (start, precision)
    assert format_life_date(start, precision) == (value if isinstance(value, str) else value.isoformat())


@pytest.mark.parametrize("value", ["\u0661\u0668\u0669\u0660", "1890-\u0660\u0665", "0000", "1890-00", "1890-02-30", "189", "1890-5", "1890-05-03T00:00", 1890, None])
def test_other_formats_are_rejected(value) -> None:
    with pytest.raises(ValueError, match="YYYY, YYYY-MM or YYYY-MM-DD"):
        parse_life_date(value)


def test_period_start_and_death_periods() -> None:
    assert period_start(date(1890, 5, 3), 9) == date(1890, 1, 1)
    assert period_start(date(1890, 5, 3), 10) == date(1890, 5, 1)
    assert period_start(date(1890, 5, 3), 11) == date(1890, 5, 3)
    # The death period must not end before the birth period starts.
    assert not death_precedes_birth("1890-05-03", "1890")
    assert not death_precedes_birth("1890-05-03", "1890-05")
    assert death_precedes_birth("1890-05-03", "1890-04")
    assert death_precedes_birth("1890", "1889")
    assert not death_precedes_birth(date(1890, 5, 3), date(1890, 1, 1), 9)
    assert death_precedes_birth(date(1890, 5, 3), date(1890, 1, 1), 11)


def test_responses_render_dates_at_their_precision() -> None:
    person = PersonResponse(
        entity_id=uuid.uuid4(), entity_type="person", name="Ada", user_id=uuid.uuid4(),
        birth_date=date(1890, 1, 1), birth_date_precision=9, death_date=date(1931, 5, 1), death_date_precision=10,
    )
    assert (person.birth_date, person.death_date) == ("1890", "1931-05")
    # A rendered record validates back unchanged, as a response round trip does.
    assert PersonResponse.model_validate(person.model_dump()) == person
    # Requests accept what responses return.
    request = PersonPatchRequest.model_validate(
        person.model_dump(include={"birth_date", "birth_date_precision", "death_date", "death_date_precision"}))
    assert request.person_values() == {
        "birth_date": date(1890, 1, 1), "birth_date_precision": 9,
        "death_date": date(1931, 5, 1), "death_date_precision": 10,
    }


@pytest_asyncio.fixture
async def people(migrated_postgres):
    sessions = async_sessionmaker(migrated_postgres, expire_on_commit=False)
    async with sessions() as session:
        db = postgres_database(session)
        user = await db.users.get_or_create(UserCreateRequest(
            display_name="Date editor", is_active=True,
            external_subject=uuid.uuid4().hex, external_issuer="issue213",
        ))
        actor = AuthContext(user_id=user.user_id, api_key_id=None,
                            authentication_method="bearer", scopes=set())
        yield SimpleNamespace(db=db, session=session, actor=actor)


async def _stored(r, entity_id):
    return (await r.session.execute(text(
        "SELECT birth_date, birth_date_precision, death_date, death_date_precision "
        "FROM pg_demo_persons WHERE entity_id = :id"), {"id": entity_id})).one()


@pytest.mark.asyncio
async def test_postgres_stores_period_start_and_precision(people):
    r = people
    made = await r.db.entities.create_person(PersonCreateRequest(
        name="Bohumil Sláma", birth_date="1868", death_date="1921-07",
    ), r.actor)
    assert (made.birth_date, made.birth_date_precision, made.death_date, made.death_date_precision) == (
        "1868", 9, "1921-07", 10)
    assert tuple(await _stored(r, made.entity_id)) == (date(1868, 1, 1), 9, date(1921, 7, 1), 10)

    # An explicit, coarser precision drops the finer parts of the submitted date.
    patched = await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(
        birth_date="1868-04-12", birth_date_precision=10,
    ), r.actor)
    assert (patched.birth_date, patched.birth_date_precision) == ("1868-04", 10)
    assert tuple(await _stored(r, made.entity_id))[:2] == (date(1868, 4, 1), 10)

    # The death year may contain the birth day; an earlier month may not.
    same_year = await r.db.entities.create_person(PersonCreateRequest(
        name="Infant", birth_date="1890-05-03", death_date="1890",
    ), r.actor)
    assert (same_year.death_date, same_year.death_date_precision) == ("1890", 9)
    with pytest.raises(InvalidPersonFieldsError, match="earlier than birth_date"):
        await r.db.entities.patch_person(same_year.entity_id, PersonPatchRequest(death_date="1890-04"), r.actor)
    # A stored month of death is checked against a new birth day.
    with pytest.raises(InvalidPersonFieldsError):
        await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(birth_date="1921-08-01"), r.actor)
    assert (await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(
        birth_date="1921-07-31"), r.actor)).birth_date == "1921-07-31"

    # Clearing a date clears its precision; merging sets both together.
    cleared = await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(death_date=None), r.actor)
    assert (cleared.death_date, cleared.death_date_precision) == (None, None)
    assert tuple(await _stored(r, made.entity_id))[2:] == (None, None)
    merged = await r.db.entities.merge_people(made.entity_id, PersonMergeBatchRequest(
        source_entity_ids=[same_year.entity_id], birth_date="1868",
    ), context=r.actor)
    assert (merged.merged_entity.birth_date, merged.merged_entity.birth_date_precision) == ("1868", 9)
    assert merged.merged_entity.death_date is None


@pytest.mark.asyncio
async def test_null_precision_without_its_date_changes_nothing(people):
    r = people
    made = await r.db.entities.create_person(PersonCreateRequest(name="Null", birth_date="1868"), r.actor)
    assert PersonPatchRequest(birth_date_precision=None).person_values() == {}
    patched = await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(
        birth_date_precision=None, death_date_precision=None, surname="Null"), r.actor)
    assert (patched.birth_date, patched.birth_date_precision, patched.surname) == ("1868", 9, "Null")
    assert tuple(await _stored(r, made.entity_id))[:2] == (date(1868, 1, 1), 9)


@pytest.mark.asyncio
async def test_writers_unaware_of_precision_keep_working(people):
    """A backend from before #213 writes dates without precisions while a release migrates."""
    r = people
    made = await r.db.entities.create_person(PersonCreateRequest(
        name="Legacy writes", birth_date="1868", death_date="1921-07"), r.actor)

    async def legacy(statement):
        await r.session.execute(text(statement), {"id": made.entity_id})
        await r.session.commit()
        r.session.expire_all()
        return tuple(await _stored(r, made.entity_id))

    # Clearing a date clears its precision.
    assert (await legacy("UPDATE pg_demo_persons SET death_date = NULL WHERE entity_id = :id"))[2:] == (None, None)
    # A full day written over a year becomes a day instead of reading back as the year.
    assert (await legacy("UPDATE pg_demo_persons SET birth_date = '1868-05-03' WHERE entity_id = :id"))[:2] == (
        date(1868, 5, 3), 11)
    assert (await r.db.entities.get_person(made.entity_id)).birth_date == "1868-05-03"
    # Setting a date on a person without one, or inserting the row with a date, stores a day.
    assert (await legacy("UPDATE pg_demo_persons SET death_date = '1930-02-01' WHERE entity_id = :id"))[2:] == (
        date(1930, 2, 1), 11)
    assert await legacy(
        "UPDATE pg_demo_persons SET birth_date = NULL, death_date = NULL WHERE entity_id = :id"
    ) == (None, None, None, None)
    await r.session.execute(text("DELETE FROM pg_demo_persons WHERE entity_id = :id"), {"id": made.entity_id})
    assert await legacy("INSERT INTO pg_demo_persons (entity_id, birth_date) VALUES (:id, '1890-03-14')") == (
        date(1890, 3, 14), 11, None, None)
    # Current writers keep their precision when another column changes.
    await r.db.entities.patch_person(made.entity_id, PersonPatchRequest(birth_date="1890"), r.actor)
    assert (await legacy("UPDATE pg_demo_persons SET surname = 'Legacy' WHERE entity_id = :id"))[:2] == (
        date(1890, 1, 1), 9)


@pytest.mark.asyncio
async def test_filters_and_sorts_use_the_period_start(people):
    r = people
    ids = {}
    for key, birth in (("year", "1890"), ("month", "1890-05"), ("day", "1890-03-14")):
        ids[key] = (await r.db.entities.create_person(PersonCreateRequest(name=key, birth_date=birth), r.actor)).entity_id
    names = {value: key for key, value in ids.items()}

    async def listed(**filter_values):
        return [names[item.entity_id] for item in (await r.db.entities.list_people(PersonListRequest(
            filter_=PersonListFilter(entity_id=list(ids.values()), **filter_values),
            sort="birth_date", limit=10))).items]

    assert await listed() == ["year", "day", "month"]
    assert await listed(birth_date_from=date(1890, 3, 1)) == ["day", "month"]
    assert await listed(birth_date_to=date(1890, 1, 1)) == ["year"]


@pytest.mark.asyncio
async def test_migration_backfills_day_precision_and_downgrades(migrated_postgres):
    async with migrated_postgres.begin() as connection:
        def migrate(sync, target, downgrade=False):
            config = migration_config()
            config.attributes["connection"] = sync
            (command.downgrade if downgrade else command.upgrade)(config, target)

        await connection.run_sync(lambda sync: migrate(sync, "d34a021b0020", True))
        user_id, dated, unknown = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
        await connection.execute(text(
            "INSERT INTO pg_demo_users (id, display_name, is_active, external_subject, external_issuer) "
            "VALUES (:id, 'Legacy', true, :subject, 'issue213')"), {"id": user_id, "subject": uuid.uuid4().hex})
        await connection.execute(text(
            "INSERT INTO pg_demo_entities (id, user_id, kind, name) VALUES "
            "(:dated, :user, 'person', 'Dated'), (:unknown, :user, 'person', 'Unknown')"),
            {"dated": dated, "unknown": unknown, "user": user_id})
        # Subtype rows directly: the deferred trigger would add them only at commit.
        await connection.execute(text(
            "INSERT INTO pg_demo_persons (entity_id, birth_date, death_date) VALUES "
            "(:dated, '1890-05-03', '1962-01-01'), (:unknown, NULL, NULL)"
        ), {"dated": dated, "unknown": unknown})

        await connection.run_sync(lambda sync: migrate(sync, "head"))
        await connection.run_sync(validate_schema)
        rows = dict((await connection.execute(text(
            "SELECT entity_id, (birth_date, birth_date_precision, death_date, death_date_precision)::text "
            "FROM pg_demo_persons"))).all())
        assert rows == {dated: "(1890-05-03,11,1962-01-01,11)", unknown: "(,,,)"}

        for statement, constraint in (
            ("UPDATE pg_demo_persons SET birth_date = '1890-01-01', birth_date_precision = -1 WHERE entity_id = :id",
             "birth_date_precision"),
            ("UPDATE pg_demo_persons SET death_date_precision = 12 WHERE entity_id = :id", "death_date_precision"),
            ("UPDATE pg_demo_persons SET death_date = '1890-04-01', death_date_precision = 10 WHERE entity_id = :id",
             "life_dates"),
        ):
            with pytest.raises(Exception, match=f"ck_pg_demo_persons_{constraint}"):
                async with connection.begin_nested():
                    await connection.execute(text(statement), {"id": dated})
        # A death year containing the birth day is stored; downgrade keeps a day inside it.
        await connection.execute(text(
            "UPDATE pg_demo_persons SET death_date = '1890-01-01', death_date_precision = 9 WHERE entity_id = :id"
        ), {"id": dated})

        async with connection.begin_nested() as nested:
            await connection.execute(text(
                "ALTER TABLE pg_demo_persons DROP CONSTRAINT ck_pg_demo_persons_death_date_precision"))
            with pytest.raises(Exception, match="ck_pg_demo_persons_death_date_precision"):
                await connection.run_sync(validate_schema)
            await nested.rollback()
        async with connection.begin_nested() as nested:
            await connection.execute(text("ALTER TABLE pg_demo_persons DISABLE TRIGGER person_date_precision"))
            with pytest.raises(Exception, match="person life-date trigger"):
                await connection.run_sync(validate_schema)
            await nested.rollback()

        # A store already at d34a021b0021, such as a retained preview, gains the trigger.
        await connection.run_sync(lambda sync: migrate(sync, "d34a021b0021", True))
        assert not await connection.scalar(text(
            "SELECT count(*) FROM pg_trigger WHERE tgname = 'person_date_precision' AND NOT tgisinternal"))
        await connection.run_sync(lambda sync: migrate(sync, "head"))
        await connection.run_sync(validate_schema)

        await connection.run_sync(lambda sync: migrate(sync, "d34a021b0020", True))
        assert (await connection.execute(text(
            "SELECT birth_date, death_date FROM pg_demo_persons WHERE entity_id = :id"), {"id": dated})).one() == (
            date(1890, 5, 3), date(1890, 5, 3))
        await connection.run_sync(lambda sync: migrate(sync, "head"))
        await connection.run_sync(validate_schema)
