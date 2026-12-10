# Developer Manual

For people who change the PeopleGatorApp code: the browser app, the API or the
database.

PeopleGatorApp lets researchers search digitized library documents for people
and link the evidence (faces on scanned pages and names in their text) to person
identities. It has two parts in one repository:

- **`people-gator-app/`**: the browser app (Vue 3, TypeScript).
- **`people-gator-api/`**: the HTTP API (Python, FastAPI) with a PostgreSQL
  database and file storage for page images.

Faces and name proposals are produced by the separate
[PeopleGator](https://github.com/LIBCAS/PeopleGator) processing tool, which sends
them to the API.

## Read in this order

| Page | You will learn |
| --- | --- |
| [Local setup](LOCAL_SETUP.md) | Run the app on your computer with sample data |
| [Architecture](ARCHITECTURE.md) | How the parts fit together, following one click from the browser to the database |
| [Code map](CODE_MAP.md) | Where everything is and which file to open for a given change |
| [Adding a feature](ADDING_A_FEATURE.md) | The steps for a change that touches the database, API and browser app |
| [Database](DATABASE.md) | Tables and how they relate, with diagrams |
| [Database migrations](DATABASE_MIGRATIONS.md) | Changing the database schema safely |
| [Testing](TESTING.md) | Which tests exist, how to run them and what to add |
| [Sample data](SAMPLE_DATA.md) | The synthetic data used locally and in PR previews |
| [Contributing](../../../CONTRIBUTING.md) | Issue → branch → commits → pull request, and the screenshots a PR needs |

## Reference

| Page | Use it for |
| --- | --- |
| [Sample data scenarios](SEED_SCENARIOS.md) | Every seeded example and how to explore it |
| [Vision](VISION.md) | Who the app is for and the proposed roadmap |
| [Wiki publishing](WIKI_PUBLISHING.md) | How these pages are published |

The HTTP endpoints, authentication and filters are in the
[API Manual](../api-manual/API_MANUAL.md). The rules every change must follow
(search and filter panels, keeping sample data current) are in
[`AGENTS.md`](../../../AGENTS.md).
