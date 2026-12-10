"""Explicit Weaviate collection schema for canonical API persistence."""

import re
from dataclasses import dataclass

from weaviate.classes.config import (
    DataType,
    Property,
    ReferenceProperty,
)

from people_gator_api.schemas.enums import FaceEmbeddingModel

# ---------------------------------------------------------------------------
# Collection names
# ---------------------------------------------------------------------------

USER_COLLECTION = "User"
SOURCE_COLLECTION = "Source"
ENTITY_COLLECTION = "Entity"
FACE_COLLECTION = "Face"
TEXT_MENTION_COLLECTION = "TextMention"

# ---------------------------------------------------------------------------
# Named vector names
# ---------------------------------------------------------------------------

FACE_VECTOR_PREFIX = "face"
NAME_VECTOR_PREFIX = "name"
FULLTEXT_VECTOR_PREFIX = "fulltext"

MICROSOFT_HARRIER_OSS_V1_0_6B = "harrier-oss-v1-0.6b"
GAUNERNST_VIT_SMALL_PATCH8_GAP_112_COSFACE_MS1MV3 = (
    FaceEmbeddingModel.gaunernst_vit_small_patch8_gap_112_cosface_ms1mv3.value
)


def _graph_ql_safe_name(value: str) -> str:
    sanitized = re.sub(r"[^0-9A-Za-z_]", "_", value)
    sanitized = re.sub(r"_+", "_", sanitized).strip("_")
    if not sanitized:
        raise ValueError(
            "Named vector identifier must not be empty after sanitization."
        )
    if sanitized[0].isdigit():
        sanitized = f"v_{sanitized}"
    return sanitized[:230]


def model_vector_name(field: str, model_identifier: str) -> str:
    """Return the stable named-vector slot shared by ingest and schema setup."""
    return _graph_ql_safe_name(field) + "_" + _graph_ql_safe_name(model_identifier)


DEFAULT_FACE_VECTOR = model_vector_name(
    FACE_VECTOR_PREFIX, GAUNERNST_VIT_SMALL_PATCH8_GAP_112_COSFACE_MS1MV3
)
DEFAULT_NAME_VECTOR = model_vector_name(
    NAME_VECTOR_PREFIX, MICROSOFT_HARRIER_OSS_V1_0_6B
)
DEFAULT_FULLTEXT_VECTOR = model_vector_name(
    FULLTEXT_VECTOR_PREFIX, MICROSOFT_HARRIER_OSS_V1_0_6B
)

FACE_VECTOR_BY_MODEL: dict[FaceEmbeddingModel, str] = {
    FaceEmbeddingModel.gaunernst_vit_small_patch8_gap_112_cosface_ms1mv3: (
        DEFAULT_FACE_VECTOR
    ),
}


def _uuid_property(name: str, description: str) -> Property:
    return Property(
        name=name,
        data_type=DataType.UUID,
        description=description,
        index_filterable=True,
        index_searchable=False,
        skip_vectorization=True,
    )


def _text_property(
    name: str,
    description: str,
    *,
    searchable: bool = True,
) -> Property:
    return Property(
        name=name,
        data_type=DataType.TEXT,
        description=description,
        index_filterable=True,
        index_searchable=searchable,
        skip_vectorization=True,
    )


def _text_array_property(
    name: str,
    description: str,
    *,
    searchable: bool = True,
) -> Property:
    return Property(
        name=name,
        data_type=DataType.TEXT_ARRAY,
        description=description,
        index_filterable=True,
        index_searchable=searchable,
        skip_vectorization=True,
    )


def _bool_property(name: str, description: str) -> Property:
    return Property(
        name=name,
        data_type=DataType.BOOL,
        description=description,
        index_filterable=True,
        index_searchable=False,
        skip_vectorization=True,
    )


def _int_property(name: str, description: str) -> Property:
    return Property(
        name=name,
        data_type=DataType.INT,
        description=description,
        index_filterable=True,
        index_searchable=False,
        index_range_filters=True,
        skip_vectorization=True,
    )


def _number_property(name: str, description: str) -> Property:
    return Property(
        name=name,
        data_type=DataType.NUMBER,
        description=description,
        index_filterable=True,
        index_searchable=False,
        index_range_filters=True,
        skip_vectorization=True,
    )


def _object_property(
    name: str,
    description: str,
    *,
    nested_properties: list[Property] | None = None,
) -> Property:
    return Property(
        name=name,
        data_type=DataType.OBJECT,
        description=description,
        index_filterable=True,
        index_searchable=False,
        nested_properties=nested_properties,
        skip_vectorization=True,
    )


def _object_array_property(
    name: str,
    description: str,
    *,
    nested_properties: list[Property],
    index_filterable: bool = True,
    skip_vectorization: bool = True,
) -> Property:
    return Property(
        name=name,
        data_type=DataType.OBJECT_ARRAY,
        description=description,
        index_filterable=index_filterable,
        nested_properties=nested_properties,
        skip_vectorization=skip_vectorization,
    )


@dataclass(frozen=True, slots=True)
class VectorSpec:
    """A self-provided named vector using a cosine HNSW index."""

    name: str


def _named_vector(name: str) -> VectorSpec:
    return VectorSpec(name=name)


def default_name_plus_fulltext_vector_config() -> list[VectorSpec]:
    return [
        _named_vector(DEFAULT_NAME_VECTOR),
        _named_vector(DEFAULT_FULLTEXT_VECTOR),
    ]


def default_fulltext_vector_config() -> list[VectorSpec]:
    return [_named_vector(DEFAULT_FULLTEXT_VECTOR)]


def default_name_vector_config() -> list[VectorSpec]:
    return [_named_vector(DEFAULT_NAME_VECTOR)]


def default_face_vector_config() -> list[VectorSpec]:
    return [_named_vector(DEFAULT_FACE_VECTOR)]


BOUNDING_BOX_PROPERTIES = [
    _int_property("x", "Bounding box left coordinate."),
    _int_property("y", "Bounding box top coordinate."),
    _int_property("width", "Bounding box width."),
    _int_property("height", "Bounding box height."),
]

FACE_KEYPOINT_PROPERTIES = [
    _text_property("type", "Keypoint type label.", searchable=False),
    _number_property("x", "Keypoint horizontal coordinate."),
    _number_property("y", "Keypoint vertical coordinate."),
]

USER_PROPERTIES: list[Property] = [
    _text_property("display_name", "Human-readable display name."),
    _bool_property("is_active", "Whether the user is active."),
    _text_property("external_subject", "OIDC subject."),
    _text_property("external_issuer", "OIDC issuer."),
    _text_property("email", "Email address."),
]

SOURCE_PROPERTIES: list[Property] = [
    _text_property("source_type", "Source kind.", searchable=False),
    _text_property("uri", "Source URI."),
    _text_property("library", "Archive library identifier.", searchable=False),
    _uuid_property("document", "Archive document identifier."),
    _uuid_property("page", "Archive page identifier."),
]

ENTITY_PROPERTIES: list[Property] = [
    _text_property("entity_type", "Entity type discriminator.", searchable=False),
    _text_property("name", "Entity-level aggregated name value."),
    _text_property("description", "Entity-level aggregated description value."),
    _text_property(
        "short_description", "Entity-level aggregated short description value."
    ),
    _text_array_property(
        "aliases",
        "Entity-level aggregated alias values.",
        searchable=True,
    ),
    _text_property("wikidata_id", "Entity-level aggregated Wikidata ID."),
    _text_property("nlcr_authority_id", "Entity-level aggregated NLCR authority ID."),
]
# Person fields. Dates are stored as YYYY-MM-DD text because Weaviate DATE
# requires a time and zone; date filters and sorts require PostgreSQL. A date is
# its period start; its Wikidata precision (9 year, 10 month, 11 day) is #213's.
PERSON_PROPERTIES: list[Property] = [
    _text_property("first_name", "Person given name."),
    _text_property("middle_names", "Person middle names."),
    _text_property("surname", "Person family name."),
    _text_property("birth_date", "Person birth date (YYYY-MM-DD).", searchable=False),
    _text_property("death_date", "Person death date (YYYY-MM-DD).", searchable=False),
]
LIFE_DATE_PRECISION_PROPERTIES: list[Property] = [
    _int_property("birth_date_precision", "Wikidata precision of the birth date."),
    _int_property("death_date_precision", "Wikidata precision of the death date."),
]
ENTITY_PROPERTIES.extend(PERSON_PROPERTIES)
ENTITY_PROPERTIES.extend(LIFE_DATE_PRECISION_PROPERTIES)

ENTITY_LINK_PROPERTIES: list[Property] = [
    _text_property("entity_link_state", "Current link state.", searchable=False),
    _uuid_property("entity_link_verified_by_user_id", "Authenticated verifier."),
    Property(name="entity_link_verified_at", data_type=DataType.DATE),
    _uuid_property(
        "linked_entity_id", "Current entity reference, for grouped aggregates."
    ),
    _uuid_property("annotation_source_id", "Source reference, for grouped aggregates."),
]
ENTITY_PROPERTIES.extend(
    [
        Property(name="last_touched_at", data_type=DataType.DATE),
        _uuid_property("last_touched_by_user_id", "Annotation actor."),
        _uuid_property("last_touched_by_api_key_id", "Annotation API key attribution."),
    ]
)
SOURCE_PROPERTIES.append(_text_property("name", "Optional document title."))

FACE_PROPERTIES: list[Property] = [
    *ENTITY_LINK_PROPERTIES,
    _text_property(
        "identifier",
        "Optional caller-provided face identifier.",
        searchable=False,
    ),
    _object_property(
        "bounding_box",
        "Bounding box coordinates.",
        nested_properties=BOUNDING_BOX_PROPERTIES,
    ),
    _object_array_property(
        "keypoints",
        "Ordered face keypoints.",
        nested_properties=FACE_KEYPOINT_PROPERTIES,
    ),
    _number_property("confidence", "Detection confidence."),
]

TEXT_MENTION_PROPERTIES: list[Property] = [
    *ENTITY_LINK_PROPERTIES,
    _text_property("name", "Entity name as it appears in the source."),
    _text_property("context", "Optional surrounding text for the mention."),
]

USER_REFERENCES: list[ReferenceProperty] = []
SOURCE_REFERENCES: list[ReferenceProperty] = []
ENTITY_REFERENCES: list[ReferenceProperty] = [
    ReferenceProperty(
        name="user",
        target_collection=USER_COLLECTION,
        description="User that created the entity.",
    ),
]
FACE_REFERENCES: list[ReferenceProperty] = [
    ReferenceProperty(
        name="entity",
        target_collection=ENTITY_COLLECTION,
        description="Entity associated with the face detection.",
    ),
    ReferenceProperty(
        name="source",
        target_collection=SOURCE_COLLECTION,
        description="Source containing the face detection.",
    ),
    ReferenceProperty(
        name="user",
        target_collection=USER_COLLECTION,
        description="User that performed the detection.",
    ),
]

TEXT_MENTION_REFERENCES: list[ReferenceProperty] = [
    ReferenceProperty(
        name="entity",
        target_collection=ENTITY_COLLECTION,
        description="Entity identified by this text mention.",
    ),
    ReferenceProperty(
        name="source",
        target_collection=SOURCE_COLLECTION,
        description="Source containing this text mention.",
    ),
]

type CollectionVectorConfig = list[VectorSpec] | None
type CollectionSpec = tuple[
    list[Property], list[ReferenceProperty], CollectionVectorConfig
]

ANNOTATION_COLLECTION_SPECS: dict[str, CollectionSpec] = {
    FACE_COLLECTION: (
        FACE_PROPERTIES,
        FACE_REFERENCES,
        default_face_vector_config(),
    ),
    TEXT_MENTION_COLLECTION: (
        TEXT_MENTION_PROPERTIES,
        TEXT_MENTION_REFERENCES,
        None,
    ),
}

NON_ANNOTATION_COLLECTION_SPECS: dict[str, CollectionSpec] = {
    USER_COLLECTION: (
        USER_PROPERTIES,
        USER_REFERENCES,
        None,
    ),
    SOURCE_COLLECTION: (
        SOURCE_PROPERTIES,
        SOURCE_REFERENCES,
        None,
    ),
    ENTITY_COLLECTION: (
        ENTITY_PROPERTIES,
        ENTITY_REFERENCES,
        default_name_plus_fulltext_vector_config(),
    ),
}

ALL_COLLECTION_SPECS: dict[str, CollectionSpec] = {
    **NON_ANNOTATION_COLLECTION_SPECS,
    **ANNOTATION_COLLECTION_SPECS,
}

# Weaviate does not update existing collections when their declarative specs
# change. Keep additive, idempotent migrations explicit so startup can safely
# bring persisted deployments forward without recreating collections or data.
ADDITIVE_PROPERTY_MIGRATIONS: dict[str, list[Property]] = {
    FACE_COLLECTION: [
        *ENTITY_LINK_PROPERTIES,
        next(p for p in FACE_PROPERTIES if p.name == "identifier"),
    ],
    TEXT_MENTION_COLLECTION: ENTITY_LINK_PROPERTIES,
    ENTITY_COLLECTION: [
        *(p for p in ENTITY_PROPERTIES if p.name.startswith("last_touched")),
        *PERSON_PROPERTIES,
        *LIFE_DATE_PRECISION_PROPERTIES,
    ],
    SOURCE_COLLECTION: [p for p in SOURCE_PROPERTIES if p.name == "name"],
}
