# Development Manual

For contributors to the PeopleGator browser application and API. Read the pages in
this order the first time; each one links to the code it describes.

| Page | Read it for |
| --- | --- |
| [Start here](../START_HERE.md) | First steps on a synthetic local instance and code navigation |
| [Contributing](../../CONTRIBUTING.md) | Issue → branch → commits → pull request, PR template and screenshot evidence |
| [Development setup](../DEVELOPMENT.md) | Dependencies, local PostgreSQL, migrate/seed, API and Vite, test stores |
| [Vision](../VISION.md) | Users, current scope and proposed roadmap |
| [Architecture](../ARCHITECTURE.md) | Modules, access rules, search, annotations and frontend structure |
| [Database](../DATABASE.md) | PostgreSQL tables, relationships and ingestion |
| [Database migrations](../../people-gator-api/docs/DATABASE-MIGRATIONS.md) | Alembic revisions, adoption and schema checks |
| [Search filters](../SEARCH_FILTERS.md) | API filters, ranking and UI filter state |
| [Entity processing filters](../../people-gator-api/docs/ENTITY-PROCESSING-FILTERS.md) | Actor and date filters on identities |
| [API keys](../../people-gator-api/docs/API-KEYS.md) | JWT and API-key authentication of API clients |
| [Aligned face crops](../../people-gator-api/docs/ALIGNED-FACE-CROPS.md) | The aligned face-crop endpoint |
| [Person thumbnails](../../people-gator-api/docs/PERSON-THUMBNAILS.md) | How a person's portrait is chosen and stored |
| [Preview seeding](../../people-gator-api/docs/PREVIEW-SEEDING.md) | The synthetic dataset behind local instances and PR previews |
| [Testing strategy](../TEST.md) | What is tested, which tests to write and how to run them |
| [Test performance](../TEST-PERFORMANCE.md) | Faster backend test runs |
| [Media upload concurrency](../../people-gator-api/docs/MEDIA-UPLOAD-CONCURRENCY.md) | Reproducing connection starvation during uploads |
| [Wiki publishing](README.md) | How these pages are generated from the repository |

The [agent instructions](../../AGENTS.md) are mandatory for every change, including
the rules for search and filter panels and for keeping the preview seed current.
Package overviews: [API](../../people-gator-api/README.md) and
[browser application](../../people-gator-app/README.md).
