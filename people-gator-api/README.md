# People Gator API

FastAPI service for person identities, aliases, source provenance, faces, OCR
mentions and reviewed evidence links. It supports typed ingestion and batch
operations, text/face search, media retrieval and processing attribution through
backend-neutral persistence and filesystem contracts. PostgreSQL/pgvector is the
primary development, CI and preview workflow; Weaviate remains an optional adapter.

## Run and test

Use Python 3.14 and the committed uv lockfile:

```sh
uv sync --locked --python 3.14
```

Follow [Development](../docs/wiki/developer-manual/LOCAL_SETUP.md) for the required PostgreSQL/local
storage `.env`, sample users, migrations, synthetic seed and startup. With those
settings configured, from this directory:

```sh
uv run --locked python -m people_gator_api.cli.database migrate
uv run --locked python -m people_gator_api.cli.seed
uv run --locked python -m people_gator_api.cli.database check
uv run --locked people-gator-api
```

Current settings require exactly one non-null `persistence.postgres` or
`persistence.weaviate` object and one non-null `storage.local` or `storage.s3`
object. Select by configuration presence, not `ENABLED` flags. Native settings
load `.env` relative to this working directory. Local storage needs no S3 keys.

`example.users.json` supplies the development-only `test` / `test` login. Copy it
to `peoplegator_api/users.json` inside the selected storage root without replacing
existing accounts. A missing users file creates an empty object, not a built-in
account. `PEOPLE_GATOR_API__PUBLIC_LOGIN__USERNAME`/`__PASSWORD` names an
account the browser app signs in as without its login page; `/api/v1/app-config`
serves it to every browser. See
[Architecture](../docs/wiki/developer-manual/ARCHITECTURE.md#access-rules) for JWT scopes, refresh
behavior and the browser's sign-in.

Run `uv run --locked pytest tests`. The
[test-store instructions](../docs/wiki/developer-manual/TESTING.md#run-the-api-tests) enable
PostgreSQL integration/schema coverage using separate disposable databases.
Never use a retained development or project store for destructive schema tests.

## Contracts and operator guides

- [Architecture](../docs/wiki/developer-manual/ARCHITECTURE.md), [Database](../docs/wiki/developer-manual/DATABASE.md) and
  [Search filters](../docs/wiki/api-manual/SEARCH_FILTERS.md) describe current implementation.
- [Persistence contracts](src/people_gator_api/persistence/README.md) and
  [Filesystem](src/people_gator_api/filesystem/README.md) describe adapter boundaries.
- [Database migrations](../docs/wiki/developer-manual/DATABASE_MIGRATIONS.md) cover bootstrap adoption;
  [production startup](../docs/wiki/deploy-manual/DATABASE_OPERATIONS.md#container-entry-points) covers validation and roles.
- [Preview seeding](../docs/wiki/developer-manual/SEED_SCENARIOS.md) describes repeatable synthetic data
  and feature maintenance.
- [API overview](../docs/wiki/api-manual/API.md) is the entry point for API clients;
  [API-key authentication](../docs/wiki/api-manual/API_KEYS.md),
  [processing filters](../docs/wiki/api-manual/ENTITY_PROCESSING_FILTERS.md),
  [aligned face crops](../docs/wiki/api-manual/ALIGNED_FACE_CROPS.md),
  [person portraits](../docs/wiki/api-manual/PERSON_THUMBNAILS.md) provide focused
  references; [issue #10 notes](../docs/issues/10/README.md) reproduce media upload
  connection starvation.
- [Deployment](../docs/wiki/deploy-manual/DEPLOY_MANUAL.md), [Observability](../docs/wiki/deploy-manual/MONITORING.md) and
  [Data maintenance](../docs/wiki/deploy-manual/DATABASE_OPERATIONS.md#repair-data-safely) cover operations;
  [PostgreSQL backups](../docs/wiki/deploy-manual/DATABASE_OPERATIONS.md#back-up-and-restore) covers the standalone
  `people_gator_api.backup` worker.

The running API exposes `/docs`, `/redoc` and `/openapi.json`. Export the local
schema with `uv run --locked python scripts/export_openapi.py /tmp/people-gator-openapi.json`
before regenerating the frontend SDK. External embedding and OpenRouter services
are optional and are not needed for synthetic development. This checkout does
not contain the separately maintained authority-import or OCR/inference packages.
