# PeopleGatorApp

> PeopleGator is output of the project Orbis Pictus – book revival for cultural and creative sectors (ID:DH23P03OVV033) funded by Ministry of Culture of the Czech Republic from research programme NAKI III. More info at [Orbis Pictus – Oživení knihy pro kulturní a kreativní odvětví](https://orbis.lib.cas.cz).
 
PeopleGatorApp helps researchers and annotators find people in digitized library
documents and connect identities to evidence. The Vue application brings scanned
pages, detected faces and OCR mentions together for search, annotation and review;
the API stores those relationships with their provenance and processing actor.

Faces and proposed names come from the separate
[PeopleGator](https://github.com/LIBCAS/PeopleGator) processing tool (LIBCAS),
which detects faces on scanned pages, proposes person names from image and text
context and sends the results to this API.

## Capabilities

| Capability | Description |
| --- | --- |
| Search and filtering | Search documents and people in the browser app; from a page, search people by a selected face or mention name. The API also searches entities, faces and pages, combining text and stored face-vector rankings with reciprocal-rank fusion. Filter by evidence counts, assignment state, verification, library, life dates and creation/modification metadata. |
| Browsing and evidence review | Browse registered documents in a configurable table, open their pages with OCR transcription, face and mention overlays, and review a person's linked faces, mentions, details and statistics. |
| Identity annotation | Create and edit people (names, aliases, life dates, external identifiers); assign, reassign, unassign and verify face and mention links; create and correct mentions from the transcription; verify pages; merge people and delete evidence with the administrator scope. |
| Data ingestion | Ingest sources, faces, model-specific vectors, OCR mentions and page assets through typed APIs, including batch operations. |
| Authentication and integrations | Sign in on the login page or as a configured public account; attribute changes to JWT users or registered API keys. Optionally connect an embedding service or OpenRouter translation service through the API. |
| Development and previews | Develop and review with deterministic synthetic data, repeatable migrations, automated tests and isolated pull-request previews. |

## Technology stack

| Component | Technologies |
| --- | --- |
| Browser application | Vue 3, TypeScript, Vue Router, TanStack Vue Query and Table, Vite, Tailwind CSS 4, shadcn-vue/Reka UI |
| API | Python 3.14, FastAPI, Pydantic, uv, async SQLAlchemy/asyncpg, Alembic |
| Data | PostgreSQL 16 (18 in CI and the shared preview/staging stack), pgvector, pg_trgm, unaccent; local or S3 object storage |
| Contracts and tests | OpenAPI-generated TypeScript SDK, Vitest, pytest |
| Deployment | Docker Compose, Traefik, GitHub Actions, GHCR; optional OpenTelemetry and OpenObserve RUM |

An optional Weaviate adapter remains in the API. PostgreSQL is the development,
CI and preview path and provides the transactional behavior described here.

## Repository structure

```text
people-gator-app/           Browser app, generated SDK and frontend tests
└── src/
    ├── App.vue            Application shell
    ├── main.ts            Browser entry point
    ├── app-config.ts      Public deployment configuration (public login)
    ├── telemetry.ts       API base URL and optional browser RUM
    ├── client/            OpenAPI-generated TypeScript SDK
    ├── components/
    │   ├── custom/        Application components
    │   └── ui/            shadcn-vue UI primitives
    ├── composables/       Shared reactive helpers and media object URLs
    ├── lib/               Shared utilities and evidence-link helpers
    ├── query/             API transport, authentication, queries and mutations
    ├── router/            Routes and sign-in guard
    ├── viewmodels/        Screen state, filters and annotation logic
    ├── views/             Documents, page editor, People, person profile and login
    └── __tests__/         Frontend contract and component tests
people-gator-api/           API package, migrations and backend tests
├── alembic/versions/      Reviewed schema migrations
└── src/people_gator_api/
    ├── app.py             FastAPI entry point and application lifecycle
    ├── settings.py        Runtime configuration
    ├── backup/            Standalone PostgreSQL backup, restore and scheduler
    ├── cli/               Server, database, seed, version and Weaviate backup commands
    ├── filesystem/        Storage contract and local/S3 adapters
    ├── media/             Page layouts, images, OCR spans and face crops
    ├── persistence/       Database contract and repositories
    │   ├── postgres/      PostgreSQL models, queries and transactions
    │   └── weaviate/      Optional Weaviate adapter
    ├── routes/
    │   └── v1/            Versioned resource endpoints and dependencies
    ├── schemas/           Validated request, response and filter types
    ├── seeding/           Deterministic synthetic preview fixtures
    ├── services/          Authentication, shared clients and external services
    └── utils/             Logging, telemetry, hashing and other helpers
docs/
├── wiki/                  All documentation, one folder per manual; published as the GitHub wiki
└── evidence/              PR screenshot evidence
deploy/                    Deployment entry points and operator files
├── people-gator-deploy/   Deployment utility: PR previews, staging, releases
├── infrastructure/        Operator-run shared PostgreSQL and Traefik
├── backup/                Backup worker image and example policies
├── runner/                Self-hosted runner install and job guard
└── prod/                  Production environment example
.github/workflows/         CI: tests, image publication, preview/staging/release deploys
.github/actions/           Deploy-tools setup action
compose.dev.yaml           Development stack with Compose Watch
compose.prod.yaml          Production stack (API, frontend, database) behind external Traefik
AGENTS.md                  Required implementation workflow and feature conventions
```

## Architecture overview

```mermaid
flowchart LR
  Browser[Vue application] --> Proxy[Traefik / HTTP routing]
  Proxy --> API[FastAPI routes and services]
  API --> Contracts[Database repositories]
  Contracts --> DB[(PostgreSQL + pgvector)]
  API --> Files[Filesystem contract]
  Files --> Storage[(Local files or S3)]
  API -. optional .-> External[Embedding / translation services]
```

Routes validate schemas and access scopes. Repositories own queries, identity
rules and mutations; media services resolve assets through the filesystem
contract. The frontend uses the generated client through query composables and
viewmodels. See [Architecture](docs/wiki/developer-manual/ARCHITECTURE.md) for the current boundaries.

## Getting started

Start with the [Developer Manual](docs/wiki/developer-manual/DEVELOPER_MANUAL.md), then follow
[Local setup](docs/wiki/developer-manual/LOCAL_SETUP.md) to install pinned dependencies, start a local
pgvector store, migrate and seed it, and run both applications. Node must satisfy
`^22.18.0 || >=24.12.0`; CI uses Node 24. Python 3.14 is required.
Synthetic fixtures and the development-only `test` / `test` account let you
exercise the app without project data or external AI credentials.

For Docker deployments, use [Deployment](docs/wiki/deploy-manual/DEPLOY_MANUAL.md) and the
[deployment entry point](docs/wiki/deploy-manual/HOW_DEPLOYMENT_WORKS.md). The CI workflow type-checks/tests the
frontend, tests backend contracts and migrations, runs the seed twice, validates
the deployment utility, publishes same-repository builds to GHCR and deploys PR
previews, staging from `main` and `v*` release tags in the same run with
[`people-gator-deploy`](docs/wiki/deploy-manual/HOW_DEPLOYMENT_WORKS.md#the-deploy-utility). Read its
[host prerequisites](docs/wiki/deploy-manual/FIRST_TIME_SETUP.md) before enabling them.

## Documentation

The [project wiki](https://github.com/DCGM/PeopleGatorApp/wiki) has four manuals.
Their pages are generated from this repository ([how](docs/wiki/developer-manual/WIKI_PUBLISHING.md)).

| Manual | For |
| --- | --- |
| [User Manual](docs/wiki/user-manual/USER_MANUAL.md) · [Uživatelská příručka](docs/wiki/user-manual/UZIVATELSKA_PRIRUCKA.md) | Searching documents and people, linking faces and mentions, similar faces, merging and verification |
| [Deploy Manual](docs/wiki/deploy-manual/DEPLOY_MANUAL.md) | Deployment, configuration, CI/CD, backups, data maintenance and observability |
| [Developer Manual](docs/wiki/developer-manual/DEVELOPER_MANUAL.md) | Setup, architecture, database, migrations, seeding, testing and contribution workflow |
| [API Manual](docs/wiki/api-manual/API_MANUAL.md) | HTTP API: authentication, resources, search filters, pagination and import order |

Read [Contributing](CONTRIBUTING.md) and the [agent instructions](AGENTS.md) before
changing anything: issue → branch → commits → PR workflow, PR template and review
evidence (including desktop/mobile screenshots).
