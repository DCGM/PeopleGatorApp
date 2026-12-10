# Testing

Which tests exist, how to run them and what to add for a change. CI runs all of
them on every pull request.

## What is tested where

| Area | Location | Tool |
| --- | --- | --- |
| Browser app: viewmodels, queries, components | `people-gator-app/src/__tests__/` | Vitest |
| API: HTTP routes and parameters | `people-gator-api/tests/routes/` | pytest |
| API: database behavior | `people-gator-api/tests/services/persistence/` | pytest + PostgreSQL |
| API: media, storage, sign-in | `people-gator-api/tests/services/` | pytest |
| Sample data | `people-gator-api/tests/services/persistence/test_preview_seed.py` | pytest + PostgreSQL |
| Deployment utility and CI workflow | `deploy/people-gator-deploy/tests/` | unittest |
| Wiki build | `docs/wiki/test_publish.py` | unittest |

## Run the browser app checks

From `people-gator-app/`:

```sh
npm run test:unit -- --run      # all Vitest tests
npm run build                   # type check and production build
```

Run one file with `npm run test:unit -- --run src/__tests__/document-filters.spec.ts`.

## Run the API tests

From `people-gator-api/`, `uv run --locked pytest tests` runs everything that
needs no database; database tests are skipped. To run those too, create two
throwaway databases next to your development database (see
[Getting started](LOCAL_SETUP.md)):

```sh
docker exec people-gator-dev-db psql -U test -d postgres \
  -c 'CREATE DATABASE people_gator_tests' -c 'CREATE DATABASE people_gator_schema_tests'
```

Then, in a separate shell:

```sh
export PEOPLE_GATOR_API__PERSISTENCE='{"postgres":{"host":"127.0.0.1","port":55432,"user":"test","password":"test","database":"people_gator_tests","schema_mode":"bootstrap"},"weaviate":null}'
export PEOPLE_GATOR_API__STORAGE='{"local":{"root":"/tmp/people-gator-tests"},"s3":null}'
export PEOPLE_GATOR_POSTGRES_TEST_URL=postgresql+asyncpg://test:test@127.0.0.1:55432/people_gator_tests
export PEOPLE_GATOR_SCHEMA_TEST_URL=postgresql+asyncpg://test:test@127.0.0.1:55432/people_gator_schema_tests
uv run --locked pytest tests -n 4 --dist=worksteal
```

`-n 4` runs four workers in parallel, each with its own private databases. Never
point these URLs at a database whose data you want to keep: the tests drop and
recreate tables.

## Run the other checks

From the repository root:

```sh
python3 docs/wiki/publish.py check                     # documentation links
python3 -m unittest discover -s docs/wiki              # wiki publisher
(cd people-gator-api && PYTHONPATH=../deploy/people-gator-deploy/src \
  uv run --locked python -B -m unittest discover -s ../deploy/people-gator-deploy/tests)
```

## What to add for a change

| You changed | Add or update |
| --- | --- |
| A repository method, constraint or migration | A persistence test against PostgreSQL |
| An endpoint, its parameters or status codes | A route test |
| Screen logic, filters, sorting | A viewmodel or `lib/` test |
| A component's behavior | A component test |
| Sample data | A case in `test_preview_seed.py`, including running the seed twice |
| The CI workflow or deployment utility | A test in `deploy/people-gator-deploy/tests/` |

Tests use synthetic data only. A pull request reports the checks you ran and
their results ([Contributing](../../../CONTRIBUTING.md)).

## What CI runs

The `ci.yml` workflow runs, in parallel: the browser app's type check and tests;
the API tests in six parts against PostgreSQL; a smoke test that migrates and
seeds a fresh database twice; the deployment utility and wiki tests. It then
builds the Docker images and deploys the PR preview
([Previews and releases](../deploy-manual/HOW_DEPLOYMENT_WORKS.md)).
