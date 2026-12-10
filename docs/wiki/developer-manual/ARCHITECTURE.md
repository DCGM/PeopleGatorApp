# Current architecture

This guide describes the checked-in implementation. The deployed environment's
data, credentials and enabled optional services can differ.

## System overview

```mermaid
flowchart LR
  subgraph clients [Clients]
    Browser["Browser<br/>reviewers and annotators"]
    Pipelines["Ingestion clients<br/>OCR, face detection, imports"]
  end
  Proxy["Traefik<br/>HTTP routing"]
  subgraph app [PeopleGator]
    Frontend["Frontend<br/>Vue app, static files"]
    API["API<br/>FastAPI"]
  end
  DB[("PostgreSQL + pgvector<br/>identities, evidence, vectors")]
  Storage[("Object storage, local or S3<br/>page images, layouts, face crops, users file")]
  Embed["Embedding service"]
  Translate["OpenRouter translation"]
  Telemetry["OpenTelemetry backend"]
  RUM["OpenObserve RUM"]
  Backup["Backup worker"]
  BackupStore[("S3 backup bucket")]

  Browser --> Proxy
  Pipelines -- "API key" --> Proxy
  Proxy -- "app pages" --> Frontend
  Proxy -- "/api, /token, /docs" --> API
  API --> DB
  API --> Storage
  API -.-> Embed
  API -.-> Translate
  API -.-> Telemetry
  Browser -.-> RUM
  Backup -.-> DB
  Backup -.-> BackupStore
```

The browser loads the Vue app and calls the API on the same host; ingestion
clients call the API directly with API keys. PostgreSQL holds identities,
evidence, links and face vectors; files such as page images, layouts, cached face
crops and the users file live in object storage. Dashed lines are optional: the
embedding and translation services, telemetry, browser monitoring and the
scheduled backup worker. In local development Vite serves the app and the API
runs as a native process (see [Development](DEVELOPMENT.md)).

## Modules and request flow

The API entry point is
[`app.py`](../../../people-gator-api/src/people_gator_api/app.py). Its lifespan initializes
the selected database and optional embedding/translation clients, then closes
them on shutdown. Versioned resource routes live under `/api/v1`; token login and
refresh (`/token/login`, `/token/refresh`) and JWK/OpenID discovery
(`/.well-known/…`) are separate routes. `/docs`, `/redoc` and
`/openapi.json` expose the current contract.

| Boundary | Responsibility |
| --- | --- |
| `schemas/` | Validated request/response types; omission versus null; portable filters |
| `routes/v1/` | HTTP parameters, scope dependencies, schemas and error responses |
| `services/` | Authentication, process-wide database/filesystem clients and optional external services |
| `persistence/contracts.py` | Typed `Database` facade and repository interfaces |
| `persistence/postgres/` | Transactions, relational constraints, filtering and ranked retrieval |
| `persistence/weaviate/` | Optional adapter, collections and backend queries |
| `filesystem/`, `media/` | Storage interface, local/S3 adapters, page layouts, images, OCR spans and face crops |
| `seeding/`, `cli/`, `alembic/`, `backup/` | Synthetic fixtures, operator commands, reviewed migrations and the standalone PostgreSQL backup worker |

### API server

```mermaid
flowchart LR
  start["people-gator-api<br/>starts uvicorn"] --> app["app.py<br/>lifespan and routers"]
  app --> routes["routes/v1<br/>endpoints, scopes, errors"]
  subgraph logic [Application logic]
    media["media<br/>images, layouts, OCR spans, face crops"]
    services["services<br/>sign-in, shared clients, external services"]
  end
  subgraph contracts [Contracts]
    db["persistence/contracts.py<br/>Database and repositories"]
    fs["filesystem<br/>Filesystem contract"]
  end
  subgraph adapters [Adapters]
    postgres[("PostgreSQL")]
    weaviate[("Weaviate, optional")]
    local[("Local files")]
    s3[("S3")]
  end
  routes --> logic
  routes --> contracts
  logic --> contracts
  contracts -. implemented by .-> adapters
  services -.-> external["Embedding and translation services"]
```

A request enters a route, which checks its scope and validates the schema, then
uses media services and the two contracts. Routes and media reach data only
through the contracts; `services` creates the configured adapters at startup and
is the only server module that imports one directly. `schemas/`, `settings.py`
and `utils/` are shared by every layer.

### Command-line tools

```mermaid
flowchart LR
  subgraph commands [Commands]
    direction TB
    dbcli["cli.database<br/>migrate, check"]
    seed["cli.seed<br/>synthetic data"]
    init["people-gator-init-db<br/>create schema"]
    backupcli["backup<br/>publish, restore, schedule"]
    wbackup["cli.weaviate_backup<br/>Weaviate backups"]
  end
  dbcli --> alembic["alembic/versions<br/>reviewed migrations"]
  dbcli --> pgschema["persistence/postgres<br/>schema check, bootstrap adoption"]
  seed --> seeding["seeding<br/>fixtures and media"]
  seeding --> contracts["Database and Filesystem contracts"]
  init --> services["services<br/>database setup"]
  alembic --> PG[("PostgreSQL")]
  pgschema --> PG
  services --> PG
  contracts --> PG
  contracts --> Files[("Local files or S3")]
  backupcli -- "pg_dump, pg_restore" --> PG
  backupcli --> BackupS3[("S3 backup bucket")]
  wbackup --> Weaviate[("Weaviate")]
```

| Command | Purpose |
| --- | --- |
| `python -m people_gator_api.cli.database migrate [--adopt-bootstrap]` | Apply reviewed Alembic migrations; adopt a store created by bootstrap mode |
| `python -m people_gator_api.cli.database check [--schema-only]` | Validate the PostgreSQL schema, triggers and constraints |
| `python -m people_gator_api.cli.seed` | Check the schema, then add the synthetic preview data, keeping review edits (see [Preview seeding](PREVIEW_SEEDING.md)) |
| `people-gator-init-db` | Create the configured backend's schema without migrations (development) |
| `people-gator-version` | Write the package's build version file |
| `python -m people_gator_api.backup publish\|restore\|schedule` | Standalone PostgreSQL backup worker; imports nothing from the application (see [Database backups](../deploy-manual/DATABASE_BACKUPS.md)) |
| `python -m people_gator_api.cli.weaviate_backup` | Create and verify native backups for the optional Weaviate store |

Run them from `people-gator-api` with the same settings as the API; the container
entry point wraps `migrate`, `seed` and `check` (see
[Production startup](../deploy-manual/PRODUCTION_STARTUP.md)).

Routes receive `DatabaseDependency`; services and seeds use repositories rather
than exposing SQLAlchemy sessions or backend clients across that boundary.
Documents, pages and images are projections of the source repository. Media is
stored outside SQL through `Filesystem`; PostgreSQL contains its identities and
relationships. See [Database](DATABASE.md).

## Access rules

`/api/v1/health`, `/api/v1/app-config`, `/api/v1/rum-config` and key discovery are public.
Other routes accept either a bearer JWT or `X-API-Key`. Sending both returns
400; missing/invalid credentials return 401; insufficient scopes return 403.
JWT login checks Argon2 hashes in the users JSON file in the configured storage.
`/token/login` takes an OAuth2 password form and grants the requested scopes, or
every scope the account holds when none is requested. The browser app reads
`GET /api/v1/app-config` at startup. With `PUBLIC_LOGIN` set, it signs in as that
public account by itself; otherwise, or after the user leaves the public account,
it shows its login page (`/login`). The public login is published to every
browser, so give that account only what anyone may do.
Refresh sessions rotate and live in process memory, so a restart invalidates
them and multiple workers require routing to the issuing worker.

Login and refresh resolve the persisted user (creating it on first login) and
reject inactive users with 403 before issuing tokens; a refresh rejected this way
also revokes its session. Identity resolution never reactivates a user. Access
tokens carry the user UUID in a signed `uid` claim. Ordinary bearer requests
check only the signature, expiry, issuer, audience, `sub`, `uid` and scopes, with
no database access. Disabling a user therefore stops new logins and refreshes,
while an issued access token keeps working until it expires after
`JWK__ACCESS_TOKEN_LIFETIME_SECONDS` (default 7200). Routes that need profile data,
such as `/api/v1/me`, load it explicitly without an active-state check. Access
tokens issued before `uid` existed are rejected with 401; clients refresh or log
in again, and the browser app refreshes such stored tokens automatically. API
keys have no token exchange, so each API-key request still resolves its user,
rejects inactive users and registers the key.

| Scope | Representative operations |
| --- | --- |
| `people-gator:browse` | Lists, searches, media reads, filter-option lookups and translation |
| `people-gator:annotate` | Create/edit identities, patch faces and mentions (links, verification, mention text), number and verify pages |
| `people-gator:ingest` | Register and read sources, create faces/mentions and upload page assets |
| `people-gator:admin` | Deletion of identities, evidence and sources, identity merges, users and face-model registration |

Scopes are explicit; do not assume admin automatically grants every other scope.
Consult each route's dependency for the precise requirement. Mutation actors
carry the database user ID and optional registered API-key ID. API-key hashes and
secrets stay in the credential file, never in the SQL registry; see
[API-key authentication](../api-manual/API_KEYS.md).

The browser signs in without requesting scopes, so its token carries every
scope the account holds, and hides controls the token's scopes do not allow.
Tokens live in `sessionStorage`, so each tab has its own session. The public
login comes from `PEOPLE_GATOR_API__PUBLIC_LOGIN__USERNAME`/`__PASSWORD`;
development sets it to `test` / `test`.

## Search and annotation behavior

GET `/api/v1/search-entities`, `/search-people`, `/search-faces`, `/search-pages`
and `/search-documents` accept namespaced query/filter parameters;
`/search-people` adds person filters and sorts such as life dates and surname. Text and selected
reference-face vectors rank candidates independently, aggregate within each
modality and combine ranks with RRF. Results use higher-is-better scores and UUID
tie-breaking. Ordinary lists use UUID order unless a resource-allowlisted
`sort`/`sort_direction` is supplied. Opaque cursors belong to their original
query/filter/sort inputs. See [Search filters](../api-manual/SEARCH_FILTERS.md).

Faces and text mentions have mandatory source provenance and optional identity
assignment. Assigned links have an `automatic`, `manual` or `verified` state;
unassigned links have no state. Verification records a server UTC timestamp and
actor. Reassigning, unlinking or transferring a link during a manual merge clears
its old verification. PostgreSQL applies transitions under locks and protects
them with constraints/triggers. Actual evidence and identity changes update
last-processing metadata in the same transaction; identical writes and reads
do not fabricate a new processing event.
Pages separately carry a verified/not-verified review state, set through
`PATCH /api/v1/pages/{page_source_id}` and counted per document.

The optional Weaviate adapter does not supply PostgreSQL transaction guarantees:
multi-object writes can partially succeed and cross-process updates use whole
object replacement. Some operations are unsupported. Do not substitute it for
the PostgreSQL migration, seed or maintenance workflows.

## Frontend

[`router/index.ts`](../../../people-gator-app/src/router/index.ts) maps `/documents`,
`/libraries/:libraryId/documents/:documentId/pages/:pageId` (the page editor),
`/people`, `/people/:personId` and `/login` to views. `/` and unknown paths
redirect to Documents. `/documents/:documentSourceId` and
`/libraries/:libraryId/documents/:documentId` open the document's first page in
the editor, `/pages/:pageSourceId` opens that page, and `/scans` only redirects
old links. `router/auth.ts` sends every other route to `/login` when no session
can be obtained (see [Access rules](#access-rules)). `src/client/` is generated
from OpenAPI;
`src/query/` owns transport, authentication, query keys and mutations;
`src/viewmodels/` owns screen state, filters, assignment and presentation logic.
Views compose `components/custom/` and shadcn-vue primitives in `components/ui/`.

```mermaid
flowchart TB
  router["router<br/>routes and sign-in guard"] --> views["views<br/>screens"]
  views --> components["components/custom<br/>application components"]
  components --> ui["components/ui<br/>shadcn-vue primitives"]
  views --> viewmodels["viewmodels<br/>screen state, filters, annotation logic"]
  components --> viewmodels
  viewmodels --> query["query<br/>transport, sign-in, queries, mutations"]
  components --> query
  query --> client["client<br/>generated OpenAPI SDK"]
  client --> API(["PeopleGator API"])
```

Arrows show the main direction of use; `lib/` and `composables/` hold helpers
shared by every layer.

TanStack Vue Query caches server state. Filters and searches are synchronized
with router query parameters; changes reset cursor pagination and select a new
cache entry. Page media uses managed object URLs. Mutations refresh dependent
caches through the groups in `src/query/invalidation.ts`, once per affected
query; image bytes have their own keys and are not refreshed by edits. Vitest covers these query,
viewmodel and component contracts. Update the SDK by exporting a local schema as
described in [Development](DEVELOPMENT.md#updating-the-api-client).

## Runtime topology

Development can run native API/Vite processes against a Docker PostgreSQL store,
or use `compose.dev.yaml` with Traefik and Compose Watch. Production-format
frontend images serve static assets through unprivileged nginx; backend images
validate the migrated PostgreSQL schema before accepting traffic. PR previews
use one database and storage volume per PR and immutable image digests. The
`people-gator-deploy` utility, run by the CI workflow's deploy jobs from the
deployed commit's checkout with GitHub Environment settings, also runs staging
and tagged releases. Secrets stay in GitHub Environments and host state
directories.
```mermaid
flowchart LR
  PR["Pull request"] --> CI
  Main["Push to main"] --> CI
  Tag["v* tag"] --> CI
  CI["GitHub Actions ci.yml<br/>tests, images, wiki check"] --> GHCR[("GHCR images")]
  CI -- "main only" --> Wiki["GitHub wiki"]
  CI --> Runners["Self-hosted runners<br/>people-gator-deploy"]
  GHCR --> Runners
  Runners --> Preview["PR preview<br/>synthetic seed"]
  Runners --> Staging["Staging<br/>staging.peoplegator.dev"]
  Runners --> Production["Production<br/>peoplegator.dev"]
```

See [Deployment](../deploy-manual/DEPLOYMENT.md) and
[Observability](../deploy-manual/OBSERVABILITY.md).
