import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from people_gator_api.persistence.contracts import FaceModelInUseError
from people_gator_api.routes.v1 import router as v1_router
from people_gator_api.routes.v1.face_models import router
from people_gator_api.services import auth_service
from people_gator_api.services.auth_scopes import (
    ADMIN_SCOPE,
    ANNOTATE_SCOPE,
    BROWSE_SCOPE,
    INGEST_SCOPE,
)
from people_gator_api.services.database_service import (
    get_database,
    get_database_context,
)


def test_model_listing_allows_browse_but_registration_requires_admin() -> None:
    app = FastAPI()
    app.include_router(router)
    operations = app.openapi()["paths"]["/face-models"]

    assert {"get", "post"} <= operations.keys()
    for method, scope in (("get", "people-gator:browse"), ("post", "people-gator:admin")):
        security = operations[method]["security"]
        assert any(
            scope in scopes
            for item in security
            for scopes in item.values()
        )


def test_face_model_registration_requires_stub_and_dimension() -> None:
    app = FastAPI()
    app.include_router(router)
    schema = app.openapi()["components"]["schemas"]["FaceModelRegisterRequest"]

    assert set(schema["required"]) == {"model_stub", "embedding_dim"}


# DELETE /face-models/{model_stub} (#215).
FULL_STUB = "gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3"


def _client(
    monkeypatch: pytest.MonkeyPatch, delete: AsyncMock, scopes: set[str] | None = None,
) -> TestClient:
    async def bearer(token: str) -> auth_service.AuthContext:
        del token
        return auth_service.AuthContext(
            user_id=uuid.uuid4(),
            authentication_method="bearer",
            scopes=scopes if scopes is not None else {ADMIN_SCOPE},
        )

    monkeypatch.setattr(auth_service, "authenticate_bearer", bearer)
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_database] = lambda: SimpleNamespace(
        face_models=SimpleNamespace(delete=delete)
    )
    app.dependency_overrides[get_database_context] = lambda: None
    client = TestClient(app)
    client.headers["Authorization"] = "Bearer synthetic"
    return client


def test_face_model_delete_is_admin_only_in_openapi() -> None:
    app = FastAPI()
    app.include_router(router)
    operation = app.openapi()["paths"]["/face-models/{model_stub}"]["delete"]

    assert "204" in operation["responses"]
    assert any(ADMIN_SCOPE in scopes for item in operation["security"] for scopes in item.values())


@pytest.mark.parametrize(
    "path",
    [
        "preview-unused-2d-v1",
        FULL_STUB,
        FULL_STUB.replace("/", "%2F"),
    ],
)
def test_admin_deletes_an_unused_model_including_stubs_with_slashes(
    monkeypatch: pytest.MonkeyPatch, path: str,
) -> None:
    delete = AsyncMock(return_value=True)

    response = _client(monkeypatch, delete).delete(f"/api/v1/face-models/{path}")

    assert response.status_code == 204, response.text
    assert response.content == b""
    delete.assert_awaited_once_with(path.replace("%2F", "/"))


def test_unknown_face_model_is_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    response = _client(monkeypatch, AsyncMock(return_value=False)).delete(
        f"/api/v1/face-models/{FULL_STUB}"
    )

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_face_model_with_vectors_is_in_use(monkeypatch: pytest.MonkeyPatch) -> None:
    delete = AsyncMock(side_effect=FaceModelInUseError("face model 'x' still has stored vectors"))

    response = _client(monkeypatch, delete).delete(f"/api/v1/face-models/{FULL_STUB}")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "face_model_in_use"


def test_backend_without_face_model_deletion_is_unsupported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    delete = AsyncMock(side_effect=NotImplementedError("Face model deletion requires PostgreSQL"))

    response = _client(monkeypatch, delete).delete("/api/v1/face-models/any-model")

    assert response.status_code == 501
    assert response.json()["detail"]["code"] == "unsupported_operation"


@pytest.mark.parametrize("scope", [BROWSE_SCOPE, ANNOTATE_SCOPE, INGEST_SCOPE])
def test_face_model_delete_requires_admin_scope(
    monkeypatch: pytest.MonkeyPatch, scope: str,
) -> None:
    delete = AsyncMock(return_value=True)

    response = _client(monkeypatch, delete, {scope}).delete(f"/api/v1/face-models/{FULL_STUB}")

    assert response.status_code == 403
    delete.assert_not_awaited()
