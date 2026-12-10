"""Administrative face embedding model registry endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path, status

from people_gator_api.persistence.contracts import FaceModelInUseError

from people_gator_api.schemas.face_models import (
    FaceModelListResponse,
    FaceModelRegisterRequest,
    FaceModelResponse,
)
from people_gator_api.services.auth_service import AdminActorDependency, BrowseActorDependency
from people_gator_api.services.database_service import DatabaseDependency
from people_gator_api.utils.http_errors import raise_api_error


router = APIRouter(tags=["face models"])


@router.post(
    "/face-models",
    response_model=FaceModelResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_face_model_route(
    payload: FaceModelRegisterRequest,
    database: DatabaseDependency,
    user: AdminActorDependency,
) -> FaceModelResponse:
    del user
    try:
        return await database.face_models.register(payload)
    except ValueError as exc:
        raise_api_error(409, "face_model_conflict", str(exc))


@router.get("/face-models", response_model=FaceModelListResponse)
async def list_face_models_route(
    database: DatabaseDependency,
    user: BrowseActorDependency,
) -> FaceModelListResponse:
    del user
    return await database.face_models.list()


@router.delete(
    "/face-models/{model_stub:path}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_face_model_route(
    model_stub: Annotated[
        str,
        Path(
            min_length=1,
            max_length=255,
            description="Registered stub; it may contain '/'.",
        ),
    ],
    database: DatabaseDependency,
    user: AdminActorDependency,
) -> None:
    """Unregister a model that has no stored vectors and drop its vector index."""
    del user
    try:
        deleted = await database.face_models.delete(model_stub)
    except NotImplementedError as exc:
        raise_api_error(501, "unsupported_operation", str(exc))
    except FaceModelInUseError as exc:
        raise_api_error(409, "face_model_in_use", str(exc))
    if not deleted:
        raise_api_error(404, "not_found", "Face model not found")


__all__ = ["router"]
