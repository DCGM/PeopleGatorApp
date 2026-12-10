# Architecture

How PeopleGatorApp fits together: the running system, the layers inside the API
and the browser app, and the path of one click through all of them.

## The system

```mermaid
flowchart LR
  subgraph clients [Clients]
    Browser["Browser<br/>reviewers and annotators"]
    Pipelines["Ingestion clients<br/>OCR, face detection, imports"]
  end
  Proxy["Traefik<br/>HTTP routing"]
  subgraph app [PeopleGatorApp]
    Frontend["Frontend<br/>Vue app, static files"]
    API["API<br/>FastAPI"]
  end
  DB[("PostgreSQL + pgvector<br/>identities, evidence, vectors")]
  Storage[("Object storage, local or S3<br/>page images, layouts, face crops, users file")]
  Embed["Embedding service"]
  Translate["OpenRouter translation"]
  Telemetry["OpenTelemetry backend"]
  RUM["OpenObserve RUM"]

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
```

- The **browser app** is a static Vue app. It talks only to the API.
- The **API** is the only part that touches the data. Ingestion clients, such as
  the [PeopleGator](https://github.com/LIBCAS/PeopleGator) processing tool, use
  the same API with API keys.
- **PostgreSQL** holds people, sources, faces, text mentions, the links between
  them and face vectors (pgvector).
- **Object storage** (a local folder or S3) holds files: page images, page
  layouts with OCR text, cached face crops and the users file.
- Dashed lines are optional services.

## Inside the API

The API is built in layers. Each layer only uses the layers below it.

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

| Layer | Job | Rule |
| --- | --- | --- |
| `schemas/` | Pydantic types for every request and response | Validation lives here, not in routes |
| `routes/v1/` | One function per endpoint: check the scope, call a repository, return a schema | Keep routes thin; no SQL |
| `services/`, `media/` | Sign-in, shared clients, external services; page images, layouts and face crops | Use the contracts, never a database session |
| `persistence/contracts.py` | The `Database` object and one repository interface per resource (`entities`, `sources`, `faces`, `text_mentions`, `users`, …) | The only way to read or write data |
| `persistence/postgres/` | The PostgreSQL implementation: models, queries, transactions | All SQL lives here |
| `filesystem/` | The `Filesystem` contract with local and S3 implementations | All file access goes through it |

Because routes only know the contracts, a database or storage change stays
inside its adapter. `persistence/weaviate/` is an optional, incomplete adapter;
PostgreSQL is the one used everywhere.

## Inside the browser app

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
  client --> API(["PeopleGatorApp API"])
```

| Layer | Job |
| --- | --- |
| `router/` | URL → screen; `auth.ts` sends users without a session to `/login` |
| `views/` | One file per screen: Documents, page editor, People, person profile, login |
| `components/custom/` | The app's components; `components/ui/` holds unchanged shadcn-vue parts |
| `viewmodels/` | Screen logic in plain TypeScript: filters, selections, sorting, what to show |
| `query/` | TanStack Query hooks: one function per API call, cache keys and cache refresh after changes |
| `client/` | Generated from the API's OpenAPI schema; never edit by hand |

Filters and search text live in the URL, so a link reproduces the screen.

## One click, end to end

What happens when a reviewer clicks **Verify** on a page:

1. `PageReviewControls.vue` (component) calls `usePagePatchMutation()` from
   `query/media.ts`.
2. The mutation calls the generated client function for
   `PATCH /api/v1/pages/{page_source_id}` with `{"verification_state": "verified"}`.
3. In the API, `patch_page_route` in `routes/v1/media.py` receives a validated
   `PagePatchRequest`. Its `AnnotatorActorDependency` rejects the call unless the
   token or API key has the annotate scope.
4. The route calls `database.sources.patch_page(...)`, a method of the
   `SourceRepository` contract.
5. `persistence/postgres/source_repository.py` updates `pg_demo_pages` in one
   transaction and records who verified it and when.
6. The route returns a `PageResponse`. Back in the browser, the mutation refreshes
   the cached page and document queries, and the **Verified** badge appears.

Almost every feature follows this path. [Adding a feature](ADDING_A_FEATURE.md)
lists the files to touch.

## Access rules

Every endpoint except health and configuration needs a bearer token (from
`POST /token/login`) or an API key. Each route declares one scope:

| Scope | Allows |
| --- | --- |
| `people-gator:browse` | Reading and searching |
| `people-gator:annotate` | Linking, verifying and editing people and evidence |
| `people-gator:ingest` | Registering sources, creating faces and mentions, uploading page files |
| `people-gator:admin` | Deleting, merging, managing users and face models |

Every change records the acting user (and API key, if one was used). The browser
hides buttons the signed-in account may not use. Details:
[API overview](../api-manual/API.md#authentication).

## Rules the data follows

- Every face and text mention belongs to one source (a page or image) and links
  to at most one person, with a state: *automatic*, *manual* or *verified*.
- Changing a link removes its verification; merging people makes moved links
  *manual*.
- PostgreSQL enforces these rules with constraints and triggers, so a bug in a
  route cannot store invalid data. See [Database](DATABASE.md).

## Command-line tools

The API package also contains commands for operators and developers:

| Command | Does |
| --- | --- |
| `python -m people_gator_api.cli.database migrate` | Apply database migrations ([Database migrations](DATABASE_MIGRATIONS.md)) |
| `python -m people_gator_api.cli.database check` | Check that the database matches the code |
| `python -m people_gator_api.cli.seed` | Load the synthetic sample data ([Sample data](SAMPLE_DATA.md)) |
| `people-gator-init-db` | Create the schema without migrations (development only) |
| `python -m people_gator_api.backup` | Back up and restore PostgreSQL ([Database operations](../deploy-manual/DATABASE_OPERATIONS.md)) |

How the code is deployed is described in the
[Deploy Manual](../deploy-manual/DEPLOY_MANUAL.md).
