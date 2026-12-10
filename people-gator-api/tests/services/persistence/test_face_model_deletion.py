"""Unregistering face models drops their HNSW index and never their vectors (#215)."""

import uuid

import pytest
from sqlalchemy import false, text
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from people_gator_api.persistence.contracts import FaceModelInUseError
from people_gator_api.persistence.postgres import face_model_repository, postgres_database
from people_gator_api.persistence.postgres.models import (
    FaceEmbedding as FaceEmbeddingRow,
    face_embedding_hnsw_index,
)
from people_gator_api.schemas.enums import FaceKeypointType
from people_gator_api.schemas.face_models import FaceModelRegisterRequest
from people_gator_api.schemas.faces import (
    BoundingBox,
    FaceCreateRequest,
    FaceEmbedding,
    Keypoint,
)
from people_gator_api.schemas.sources import PageCreateRequest
from people_gator_api.schemas.users import UserCreateRequest

UNUSED = "synthetic/unused-2d-v1"
USED = "synthetic/used-2d-v1"


def _index_name(stub: str, dim: int) -> str:
    # Building the definition attaches it to the table; conftest restores that.
    name = face_embedding_hnsw_index(stub, dim).name
    assert name is not None
    return name


async def _index_exists(engine: AsyncEngine, name: str) -> bool:
    async with engine.connect() as connection:
        return bool(await connection.scalar(
            text("SELECT to_regclass(:name) IS NOT NULL"), {"name": name}
        ))


async def _stored_state(engine: AsyncEngine) -> tuple[list[str], int]:
    async with engine.connect() as connection:
        stubs = (await connection.scalars(
            text("SELECT stub FROM pg_demo_face_models ORDER BY stub")
        )).all()
        vectors = await connection.scalar(
            text(f"SELECT count(*) FROM {FaceEmbeddingRow.__tablename__}")
        )
    return list(stubs), int(vectors or 0)


async def _seed(engine: AsyncEngine) -> None:
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        db = postgres_database(session)
        actor = await db.users.get_or_create(UserCreateRequest(
            display_name="Synthetic model admin", is_active=True,
            external_subject="face-model-delete", external_issuer="test",
        ))
        for stub in (UNUSED, USED):
            await db.face_models.register(FaceModelRegisterRequest(model_stub=stub, embedding_dim=2))
        page, _ = await db.sources.get_or_create_page(
            PageCreateRequest(library="synthetic", document_id=uuid.uuid4(), page_id=uuid.uuid4()),
            context=actor,
        )
        await db.faces.create(FaceCreateRequest(
            identifier="synthetic-face",
            bounding_box=BoundingBox(x=1, y=1, width=10, height=10),
            confidence=0.9,
            keypoints=[Keypoint(type=t, x=2, y=2) for t in FaceKeypointType],
            source_id=page.source_id,
            embeddings=[FaceEmbedding(model_identifier=USED, vector=[1.0, 0.0])],
        ), actor)


@pytest.mark.asyncio
async def test_delete_drops_unused_model_and_index_but_refuses_models_with_vectors(
    migrated_postgres: AsyncEngine,
) -> None:
    unused_index, used_index = _index_name(UNUSED, 2), _index_name(USED, 2)
    await _seed(migrated_postgres)
    assert await _index_exists(migrated_postgres, unused_index)
    assert await _index_exists(migrated_postgres, used_index)

    async with async_sessionmaker(migrated_postgres, expire_on_commit=False)() as session:
        db = postgres_database(session)
        with pytest.raises(FaceModelInUseError, match="still has stored vectors"):
            await db.face_models.delete(USED)
        assert await db.face_models.delete("synthetic/not-registered") is False
        assert await db.face_models.delete(UNUSED) is True
        assert [item.model_stub for item in (await db.face_models.list()).items] == [USED]
        assert await db.face_models.delete(UNUSED) is False

    # Bootstrap metadata no longer recreates the dropped index.
    assert unused_index not in {item.name for item in FaceEmbeddingRow.__table__.indexes}
    assert not await _index_exists(migrated_postgres, unused_index)
    # The refused model, its index and its vector are untouched.
    assert await _index_exists(migrated_postgres, used_index)
    assert await _stored_state(migrated_postgres) == ([USED], 1)

    # An unregistered stub can be registered again, with a fresh index.
    async with async_sessionmaker(migrated_postgres, expire_on_commit=False)() as session:
        await postgres_database(session).face_models.register(
            FaceModelRegisterRequest(model_stub=UNUSED, embedding_dim=4)
        )
    assert await _index_exists(migrated_postgres, _index_name(UNUSED, 4))


@pytest.mark.asyncio
async def test_restrict_foreign_key_still_guards_a_vector_the_check_missed(
    migrated_postgres: AsyncEngine, monkeypatch: pytest.MonkeyPatch,
) -> None:
    used_index = _index_name(USED, 2)
    await _seed(migrated_postgres)

    class _MissedCheck:
        """Stand-in for a vector that appears after the existence check."""

        def where(self, *_):
            from sqlalchemy import exists

            return exists().where(FaceEmbeddingRow.model_id.is_not(None), false())

    monkeypatch.setattr(face_model_repository, "exists", _MissedCheck)
    async with async_sessionmaker(migrated_postgres, expire_on_commit=False)() as session:
        with pytest.raises(FaceModelInUseError):
            await postgres_database(session).face_models.delete(USED)

    assert await _index_exists(migrated_postgres, used_index)
    assert await _stored_state(migrated_postgres) == ([UNUSED, USED], 1)
