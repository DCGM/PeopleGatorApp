# PostgreSQL schema and ingestion

The primary store is PostgreSQL 16 with `vector`, `pg_trgm` and `unaccent`
extensions. The current relational definition is
[`persistence/postgres/models.py`](../../../people-gator-api/src/people_gator_api/persistence/postgres/models.py);
reviewed schema changes live in [`alembic/versions/`](../../../people-gator-api/alembic/versions/).
The historical `pg_demo_` table prefix remains in the active application schema.

## Structure

Three views of the same schema: the overview shows what links to what, the
complete schema adds the main columns, and the last diagram shows which user or
API key owns, created, changed or verified a record.

### Overview

Arrows with a hollow triangle point from a subtype to its base type. People are
the only entity subtype and faces the only image-occurrence subtype today.

```mermaid
classDiagram
  direction LR
  Entity <|-- Person
  Source <|-- Document
  Source <|-- Page
  Source <|-- Image
  ImageOccurrence <|-- Face
  Source "1" --> "*" TextMention : contains
  Source "1" --> "*" ImageOccurrence : contains
  TextMention "*" --> "0..1" Entity : linked to
  ImageOccurrence "*" --> "0..1" Entity : linked to
  Document "1" .. "*" Page : same library and document_id
```

| Type | Meaning |
| --- | --- |
| Entity, Person | An identity; a person adds structured names and life dates. |
| Source: Document, Page, Image | Where evidence comes from: a registered archive document, one scanned page of it, or any image URL. |
| TextMention | A name found in a source's text (OCR). |
| ImageOccurrence, Face | A region of a source's image; a face adds detection keypoints and vectors. |

Evidence (text mentions and image occurrences) always belongs to one source and
links to at most one entity, with a link state (Automatic, Manual, Verified).
A page names its document by `(library, document_id)`, not by a foreign key, so
pages may exist before their document is registered.

### Complete schema

Main columns of every application table, without the user and API-key columns
shown in the next diagram. Subtype tables share their base row's ID.

```mermaid
erDiagram
  ENTITIES ||--o| PERSONS : "subtype"
  ENTITIES ||--o{ ALIASES : "has"
  ENTITIES |o--o{ TEXT_MENTIONS : "linked to"
  ENTITIES |o--o{ IMAGE_OCCURRENCES : "linked to"
  ENTITIES }o--o| FACES : "portrait"
  SOURCES ||--o| DOCUMENTS : "subtype"
  SOURCES ||--o| PAGES : "subtype"
  SOURCES ||--o| IMAGES : "subtype"
  SOURCES ||--o{ TEXT_MENTIONS : "contains"
  SOURCES ||--o{ IMAGE_OCCURRENCES : "contains"
  DOCUMENTS ||..o{ PAGES : "same library and document_id"
  IMAGE_OCCURRENCES ||--o| FACES : "subtype"
  FACES ||--o{ FACE_EMBEDDINGS : "has"
  FACE_MODELS ||--o{ FACE_EMBEDDINGS : "defines"

  ENTITIES {
    uuid id PK
    string kind "person for people"
    text name
    text short_description
    text description
    string wikidata_id
    string nlcr_authority_id
    uuid thumbnail_face_id FK "portrait face"
    string thumbnail_mode "automatic or manual"
  }
  PERSONS {
    uuid entity_id PK, FK
    text first_name
    text middle_names
    text surname
    date birth_date
    smallint birth_date_precision
    date death_date
    smallint death_date_precision
  }
  ALIASES {
    uuid id PK
    uuid entity_id FK
    text name
  }
  SOURCES {
    uuid id PK
    text url UK
    string source_type "document, page or image"
  }
  DOCUMENTS {
    uuid id PK, FK
    string library
    uuid document_id "archive document UUID"
    text name
  }
  PAGES {
    uuid id PK, FK
    string library
    uuid document_id "archive document UUID"
    uuid page_id "archive page UUID"
    int page_number
    enum verification_state
  }
  IMAGES {
    uuid id PK, FK
  }
  TEXT_MENTIONS {
    uuid id PK
    uuid source_id FK
    uuid entity_id FK
    enum entity_link_state
    text mention
    text context
  }
  IMAGE_OCCURRENCES {
    uuid id PK
    uuid source_id FK
    uuid entity_id FK
    enum entity_link_state
    string occurrence_type "face"
    jsonb roi
  }
  FACES {
    uuid id PK, FK
    float confidence
    text identifier
    float_array keypoints "five 2-D points"
    string_array keypoint_types
  }
  FACE_MODELS {
    string stub PK
    int embedding_dim
  }
  FACE_EMBEDDINGS {
    uuid face_id PK, FK
    string model_id PK, FK
    vector embedding
  }
```

### Users and API keys

Changes record the acting user and, for requests made with an API key, also the
key; records stored before this tracking may have none. Users and keys that any
record references cannot be deleted.

```mermaid
erDiagram
  USERS ||--o{ API_KEYS : "owns"
  USERS ||--o{ ENTITIES : "owns"
  USERS ||--o{ FACES : "detected"
  USERS |o--o{ ENTITIES : "created, last changed"
  USERS |o--o{ SOURCES : "created, last changed"
  USERS |o--o{ TEXT_MENTIONS : "created, last changed, verified link"
  USERS |o--o{ IMAGE_OCCURRENCES : "created, last changed, verified link"
  USERS |o--o{ PAGES : "verified"
  API_KEYS |o--o{ ENTITIES : "created, last changed"
  API_KEYS |o--o{ SOURCES : "created, last changed"
  API_KEYS |o--o{ TEXT_MENTIONS : "created, last changed"
  API_KEYS |o--o{ IMAGE_OCCURRENCES : "created, last changed"
  API_KEYS |o--o{ PAGES : "verified"

  USERS {
    uuid id PK
    text display_name
    bool is_active
    text external_subject
    text external_issuer
    text email
  }
  API_KEYS {
    uuid id PK
    text identifier UK
    text display_name
    uuid user_id FK
  }
```

| Columns | On | Meaning |
| --- | --- | --- |
| `user_id` | entities, faces | Owner of the entity; user who stored the face detection |
| `created_at`, `created_by_user_id`, `created_by_api_key_id` | entities, sources, text mentions, image occurrences | Who created the record and when |
| `last_touched_at`, `last_touched_by_user_id`, `last_touched_by_api_key_id` | entities, sources, text mentions, image occurrences | Who changed the record last and when |
| `entity_link_verified_by_user_id`, `entity_link_verified_at` | text mentions, image occurrences | Who verified the link to the entity and when |
| `verified_by_user_id`, `verified_by_api_key_id`, `verified_at` | pages | Who verified the page and when |

## Tables

| SQL table | Purpose and relationships |
| --- | --- |
| `pg_demo_users` | Actor identities; referenced users cannot be deleted |
| `pg_demo_api_keys` | Stable API-key identifier/display name and owning user; no credentials |
| `pg_demo_entities` | Shared identity base: `kind` (`person` for people), name, description, short description, Wikidata/NLCR authority IDs, owner (`user_id`), portrait face reference and creation/last-touch metadata |
| `pg_demo_persons` | Person subtype keyed by `entity_id`: optional first/middle/surname and birth/death dates with their precisions; cascades with its entity. A deferred `ensure_person` trigger adds the row for any person inserted without it, and schema validation rejects people lacking one (#123) |
| `pg_demo_aliases` | Entity aliases; cascade when their identity is deleted |
| `pg_demo_sources` | Unique canonical URL, source type and creation/last-touch metadata |
| `pg_demo_documents` | Source subtype: library, archive document UUID and optional name |
| `pg_demo_pages` | Source subtype: library, document UUID, page UUID, page number and verification |
| `pg_demo_images` | Source subtype for arbitrary image URLs |
| `pg_demo_text_mentions` | Text/OCR occurrence and context, source, optional entity, link state/verification and creation/last-touch metadata |
| `pg_demo_image_occurrences` | Visual occurrence base (type, ROI), source, optional entity, link state/verification and creation/last-touch metadata |
| `pg_demo_faces` | Visual subtype: confidence, optional identifier, five 2-D keypoints with their types, and detecting user |
| `pg_demo_face_models` | Registered model stub and fixed embedding dimension |
| `pg_demo_face_embeddings` | One vector per face/model pair; cascades with the face |
| `alembic_version` | Migration history marker used during runtime validation |

Entities, sources and visual occurrences use joined-table inheritance: subtype
IDs are also foreign keys to their base rows. A page's archive `document_id` is not a
foreign key to a registered document row. Pages can exist before document
registration; document evidence is scoped by `(library, document_id)`.

## Key rules

- **Sources.** A document is identified by `(library, document_id)`, a page adds
  `page_id`, an image by its URL. These archive IDs differ from the internal
  `source_id` UUIDs the API returns. Registering the same source twice returns
  the existing one.
- **Deleting.** Deleting a person unlinks their evidence; the faces and mentions
  stay. Deleting a source deletes its faces and mentions.
- **Links.** A face or mention has a link state exactly when it is linked to an
  entity, and verification details exactly when it is verified. When a link is
  removed, the `clear_entity_link` trigger clears its state and verification.
- **Faces** have exactly five 2-D keypoints. Each face has at most one vector per
  registered face model; vectors must match the model's dimension and must not be
  all zeros. Registering a model creates its vector search index; unregistering
  an unused model drops it. A model with vectors cannot be unregistered.
- **Pages** have an optional page number (position in the document; gaps and
  duplicates are allowed) and a verification state with who verified them and
  when. A document counts as verified when all its registered pages are.

### Who created and changed a record

Entities, sources, text mentions and image occurrences record creation
(`created_at`, `created_by_user_id`, `created_by_api_key_id`) and their latest
change (`last_touched_at`, `last_touched_by_user_id`, `last_touched_by_api_key_id`).
The API key is set only for key requests. Records stored before these columns
existed keep null creation and touch values. On sources, mentions and image
occurrences a `*_touch` check allows either all-null touch fields or a time with
its user. Missing history must not be invented during repair. See
[Data maintenance](../deploy-manual/DATABASE_OPERATIONS.md#repair-data-safely).

### Life dates

`birth_date` and `death_date` store the start of their period, with
`birth_date_precision` and `death_date_precision` on Wikidata's 0–11 scale
(9 year, 10 month, 11 day). Checks require a date and its precision to be set
together within that range. The life-date check compares the death date with the
birth date truncated to the death's precision, so a death known only to its year
or month may fall in the same period as a precise birth. A `person_date_precision`
BEFORE INSERT OR UPDATE trigger keeps older writers working: a date stored without
a precision, or one that is not its period's start, becomes a day; a cleared date
clears its precision. Schema validation compares these checks and the trigger.

### Portraits

`thumbnail_face_id` references the person's portrait face (`ON DELETE SET NULL`)
and `thumbnail_mode` is `automatic` or `manual`. Checks require a face in manual
mode and keep non-person entities automatic without a face. Triggers fill and
validate the choice (`select_thumbnail`), repair it after face inserts
(`thumbnail_face_insert`) and reassignments (`thumbnail_reassignment`), using
`pg_demo_repair_thumbnail`. See [person portraits](../api-manual/PERSON_THUMBNAILS.md).

### Search indexes

Names, aliases and mention texts are searched with accent-insensitive trigram
indexes (`demo_unaccent`) and full-text columns. Face vectors use one cosine HNSW
index per face model. How search uses them is described in the
[persistence contract](../../../people-gator-api/src/people_gator_api/persistence/README.md)
and in [Search filters](../api-manual/SEARCH_FILTERS.md).

## Ingestion order

1. Configure the database and filesystem, migrate, and provision users/access.
2. Register face models through the admin API before ingesting their vectors.
   PeopleGator sends `gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3`, the
   search default. Unregister a mistaken model with
   `DELETE /api/v1/face-models/{model_stub}` before it has vectors.
3. Register document, page or image sources through the ingest API. Keep returned
   internal source UUIDs; do not substitute an archive ID.
4. Create identities with annotation access, then faces and OCR mentions with
   ingestion access. Every referenced source, user, entity and face must exist.
5. Upload page images/layouts using the page source UUID and ingestion scope.
   Use the filesystem contract and canonical media-key helpers for direct tools.
6. Review assignments using annotation access; reserve deletion and merging for
   administrative workflows. Carry the real actor context through every mutation.

Batch results preserve input order, but portable interfaces do not promise
atomicity across all adapters. Check operation results and make import retries
idempotent. Patch omission preserves a value; explicit null clears nullable
fields. Use validated schemas instead of ORM shortcuts for ingestion.

The synthetic seeder follows these same contracts, adds missing fixtures and
preserves review edits/checkpoints. It needs migrated PostgreSQL and local
storage, but no inference services. See
[Sample data](SAMPLE_DATA.md).

## Changing the schema

Change `models.py` and add a migration; see [Database migrations](DATABASE_MIGRATIONS.md).
