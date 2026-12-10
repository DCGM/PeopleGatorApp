# Code map

Where things are, and which file to open for a given change.

## The repository

```text
people-gator-app/        Browser app (Vue 3, TypeScript)
people-gator-api/        HTTP API (Python, FastAPI), migrations and backend tests
deploy/                  Deployment utility, shared infrastructure, runners, backup worker
docs/wiki/               All documentation (this wiki)
docs/evidence/           Screenshot evidence for pull requests
compose.*.yaml           Docker Compose stacks: development, live preview, production
.github/workflows/ci.yml The single CI/CD workflow
AGENTS.md                Rules every change must follow
CONTRIBUTING.md          How to work on an issue and open a pull request
```

## The API: `people-gator-api/src/people_gator_api/`

| Folder or file | Contains |
| --- | --- |
| `app.py` | Creates the FastAPI app, opens the database at startup, registers routes |
| `settings.py` | Every setting, read from `PEOPLE_GATOR_API__*` environment variables |
| `routes/v1/` | Endpoints, one file per area: `people.py`, `entities.py`, `media.py` (documents, pages, images and their files), `sources.py` (generic sources), `annotations.py` (faces), `text_mentions.py`, `search.py`, `users.py` … |
| `routes/v1/query_dependencies.py` | Turns `filter.*`, `query.*` and sort parameters into request objects |
| `schemas/` | Request and response types: `entities.py`, `sources.py`, `faces.py`, `mentions.py`, `search.py`, `sorting.py`, `enums.py` … |
| `persistence/contracts.py` | `Database` and the repository interfaces |
| `persistence/postgres/models.py` | The SQLAlchemy tables |
| `persistence/postgres/*_repository.py` | The queries for each resource |
| `persistence/postgres/schema.py` | The startup check that the database matches `models.py` |
| `services/` | Sign-in and tokens (`auth_service.py`, `jwk_service.py`), API keys, database and storage setup, embedding and translation clients |
| `media/` | Page images, page layouts (OCR), text-mention highlights, aligned face crops |
| `filesystem/` | Local and S3 file storage behind one interface |
| `seeding/` | The synthetic sample data: `fixtures.py` (what), `preview.py` (how it is loaded) |
| `cli/` | Commands: `database.py` (migrate, check), `seed.py`, `server.py` |
| `backup/` | The standalone PostgreSQL backup worker |
| `../alembic/versions/` | Database migrations, numbered `d34a021b00NN_*.py` |
| `../tests/` | Backend tests: `routes/` (HTTP), `services/persistence/` (database), `services/media/`, … |

## The browser app: `people-gator-app/src/`

| Folder or file | Contains |
| --- | --- |
| `router/index.ts`, `router/auth.ts` | Routes and the sign-in guard |
| `views/` | Screens: `DocumentListView`, `DocumentPageView` (page editor), `PeopleSearchView`, `PersonDetailView`, `LoginView` |
| `components/custom/` | App components, for example `DocumentTable`, `SelectedFaceItem` (face card), `ScanPeoplePanel`, `PersonFacesPanel`, `DocumentFilters` |
| `components/ui/` | shadcn-vue building blocks; do not modify |
| `viewmodels/` | Screen logic: `document-table.ts`, `document-filters.ts`, `person-detail.ts`, `person-discovery.ts`, `scan-sidebar.ts`, `assignment.ts` … |
| `query/` | API calls and caching: `people.ts`, `pages.ts`, `media.ts`, `faces.ts`, `text-mentions.ts`, `keys.ts` (cache keys), `invalidation.ts` (what to refresh after a change) |
| `client/` | Generated API client; regenerate, never edit |
| `lib/` | Small shared helpers: link states, verification labels, sorting, dates |
| `__tests__/` | Vitest tests, named after what they test |

## I want to …

| Change | Start in |
| --- | --- |
| Add or change an API endpoint | `routes/v1/<area>.py`, then `schemas/<area>.py` |
| Add a field to a person, page, face or mention | `schemas/`, `persistence/postgres/models.py`, a new migration, the repository; see [Adding a feature](ADDING_A_FEATURE.md) |
| Change how search ranks or filters | `persistence/postgres/entity_repository.py`, `search_resolution.py`, `routes/v1/query_dependencies.py` |
| Change who may call an endpoint | The `*ActorDependency` on the route (`services/auth_service.py`) |
| Change what a screen shows | `views/<Screen>.vue` and its `viewmodels/` file |
| Change a filter panel | `components/custom/*Filters.vue` and `viewmodels/*-filters.ts`; follow the panel rules in `AGENTS.md` |
| Change what refreshes after an edit | `query/invalidation.ts` and the mutation in `query/` |
| Add sample data for a feature | `seeding/fixtures.py`, `seeding/preview.py`; see [Sample data](SAMPLE_DATA.md) |
| Change a setting or add one | `settings.py`, then the [configuration reference](../deploy-manual/CONFIGURATION.md) |
