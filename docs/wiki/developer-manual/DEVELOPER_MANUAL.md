# Developer Manual

For contributors to the PeopleGatorApp browser application and API. Read the pages in
this order the first time; each one links to the code it describes.

| Page | Read it for |
| --- | --- |
| [Start here](START_HERE.md) | First steps on a synthetic local instance and code navigation |
| [Contributing](../../../CONTRIBUTING.md) | Issue → branch → commits → pull request, PR template and screenshot evidence |
| [Development setup](DEVELOPMENT.md) | Dependencies, local PostgreSQL, migrate/seed, API and Vite, test stores |
| [Vision](VISION.md) | Users, current scope and proposed roadmap |
| [Architecture](ARCHITECTURE.md) | Modules, access rules, search, annotations and frontend structure |
| [Database](DATABASE.md) | PostgreSQL tables, relationships and ingestion |
| [Database migrations](DATABASE_MIGRATIONS.md) | Alembic revisions, adoption and schema checks |
| [Preview seeding](PREVIEW_SEEDING.md) | The synthetic dataset behind local instances and PR previews |
| [Testing strategy](TEST.md) | What is tested, which tests to write and how to run them |
| [Test performance](TEST_PERFORMANCE.md) | Faster backend test runs |
| [Media upload concurrency](MEDIA_UPLOAD_CONCURRENCY.md) | Reproducing connection starvation during uploads |
| [Wiki publishing](WIKI_PUBLISHING.md) | How these pages are generated from the repository |

The HTTP endpoints, authentication and filters are documented in the
[API Manual](../api-manual/API_MANUAL.md). The [agent instructions](../../../AGENTS.md) are mandatory for every change, including
the rules for search and filter panels and for keeping the preview seed current.
Package overviews: [API](../../../people-gator-api/README.md) and
[browser application](../../../people-gator-app/README.md).
