import re

from people_gator_api.persistence.weaviate import schema as weaviate_schema


def test_source_schema_stores_archive_identity_at_top_level() -> None:
    property_names = {property_.name for property_ in weaviate_schema.SOURCE_PROPERTIES}

    assert "metadata" not in property_names
    assert {"source_type", "uri", "library", "document", "page"} <= property_names


def test_entity_schema_has_no_direct_source_reference() -> None:
    reference_names = {
        reference.name for reference in weaviate_schema.ENTITY_REFERENCES
    }

    assert reference_names == {"user"}


def test_face_schema_has_optional_external_identifier_property() -> None:
    properties = {
        property_.name: property_ for property_ in weaviate_schema.FACE_PROPERTIES
    }

    assert "identifier" in properties
    assert properties["identifier"].dataType == weaviate_schema.DataType.TEXT
    assert weaviate_schema.ADDITIVE_PROPERTY_MIGRATIONS[weaviate_schema.FACE_COLLECTION] == [*weaviate_schema.ENTITY_LINK_PROPERTIES, properties["identifier"]]


def test_text_mention_schema_links_to_entity_and_source() -> None:
    property_names = {
        property_.name for property_ in weaviate_schema.TEXT_MENTION_PROPERTIES
    }
    references = {
        reference.name: reference
        for reference in weaviate_schema.TEXT_MENTION_REFERENCES
    }

    assert property_names == {"name", "context", *(p.name for p in weaviate_schema.ENTITY_LINK_PROPERTIES)}
    assert references["entity"].target_collection == weaviate_schema.ENTITY_COLLECTION
    assert references["source"].target_collection == weaviate_schema.SOURCE_COLLECTION
    assert weaviate_schema.TEXT_MENTION_COLLECTION in weaviate_schema.ALL_COLLECTION_SPECS


def test_default_named_vectors_are_graphql_safe() -> None:
    graph_ql_name_pattern = re.compile(r"^[_A-Za-z][_0-9A-Za-z]{0,229}$")

    assert graph_ql_name_pattern.fullmatch(weaviate_schema.DEFAULT_FACE_VECTOR)
    assert graph_ql_name_pattern.fullmatch(weaviate_schema.DEFAULT_NAME_VECTOR)
    assert graph_ql_name_pattern.fullmatch(weaviate_schema.DEFAULT_FULLTEXT_VECTOR)


def test_user_schema_has_no_polymorphic_or_agent_fields() -> None:
    property_names = {property_.name for property_ in weaviate_schema.USER_PROPERTIES}

    assert property_names == {
        "display_name",
        "is_active",
        "external_subject",
        "external_issuer",
        "email",
    }
    assert weaviate_schema.USER_COLLECTION == "User"
    assert weaviate_schema.ENTITY_REFERENCES[0].name == "user"
    assert weaviate_schema.FACE_REFERENCES[-1].name == "user"


def test_default_face_vector_matches_the_model_peoplegator_sends() -> None:
    from people_gator_api.schemas.enums import DEFAULT_FACE_EMBEDDING_MODEL

    # Ingest writes model_vector_name(prefix, model_identifier); it must land in
    # the named vector the Face collection is created with (#215).
    assert DEFAULT_FACE_EMBEDDING_MODEL == "gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3"
    assert weaviate_schema.DEFAULT_FACE_VECTOR == weaviate_schema.model_vector_name(
        weaviate_schema.FACE_VECTOR_PREFIX, DEFAULT_FACE_EMBEDDING_MODEL
    )
    assert weaviate_schema.DEFAULT_FACE_VECTOR == "face_gaunernst_vit_small_patch8_gap_112_cosface_ms1mv3"
