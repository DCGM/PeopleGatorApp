# Adding a feature

The steps for a change that goes from the database to the screen. The example is
page verification: a reviewer marks a page as verified, and documents show how many
of their pages are verified. Skip the steps your change does not need.

Before you start, open or pick a GitHub issue and create its branch and worktree
([Contributing](../../../CONTRIBUTING.md)).

## 1. Describe the data in `schemas/`

Add the new fields to the request and response types, for example
`verification_state` on `PagePatchRequest` and `PageResponse` in
`schemas/sources.py`, and a new enum in `schemas/enums.py`.

- Optional request fields use the project's "missing" value, so *omitted* (keep
  as is) differs from `null` (clear it).
- Write a field description; it becomes the API documentation.

## 2. Store it: model and migration

1. Add the column and its constraints to `persistence/postgres/models.py`.
2. Add a migration `alembic/versions/d34a021b00NN_<name>.py` with the next number
   and `down_revision` set to the previous one. Existing rows need a sensible
   value (pages start as *not verified*).
3. Run `python -m people_gator_api.cli.database migrate`, then `check`. The check
   compares the database with `models.py` and fails on any difference.

See [Database migrations](DATABASE_MIGRATIONS.md).

## 3. Read and write it in the repository

- If you need a new operation, declare it on the repository interface in
  `persistence/contracts.py` (for example `SourceRepository.patch_page`).
- Implement it in `persistence/postgres/<resource>_repository.py`. Record the
  acting user from the `context` argument, as other changes do.
- New filters go into the request types and `routes/v1/query_dependencies.py`;
  new sort keys into `schemas/sorting.py`.

## 4. Expose it in a route

Add or extend the endpoint in `routes/v1/<area>.py`. Choose the scope with the
dependency type, for example `AnnotatorActorDependency` for edits and
`BrowseActorDependency` for reads. Keep the route short: validate, call the
repository, return the response or a 404.

## 5. Test the backend

- Database behavior: `tests/services/persistence/test_<feature>.py`, run against
  a real PostgreSQL test database.
- HTTP behavior (status codes, parameters): `tests/routes/test_<area>.py`.

See [Testing](TESTING.md).

## 6. Regenerate the browser app's API client

From `people-gator-api/`, then `people-gator-app/`:

```sh
uv run --locked python scripts/export_openapi.py /tmp/people-gator-openapi.json
npm run openapi-ts -- --input /tmp/people-gator-openapi.json
npm run type-check
```

Commit the changed files in `src/client/`. Never edit them by hand.

## 7. Show it in the browser app

1. **Query**: add or extend the hook in `query/<area>.ts` (here
   `usePagePatchMutation` in `query/media.ts`). After a change, refresh the
   affected caches (`query/invalidation.ts`).
2. **Logic**: put decisions (what to show, labels, sorting) in a
   `viewmodels/` or `lib/` file, so you can test it without the screen.
3. **Screen**: use it in a component (`PageReviewControls.vue`,
   `VerificationBadge.vue`) and the view.
4. **Tests**: add a Vitest file in `src/__tests__/`.

Filter and search panels must follow the panel rules in [`AGENTS.md`](../../../AGENTS.md).

## 8. Add sample data

PR previews and local instances use synthetic data, so every visible feature
needs an example there: a few records in `seeding/fixtures.py` and
`seeding/preview.py`, a test in `tests/services/persistence/test_preview_seed.py`
and an entry in [Sample data scenarios](SEED_SCENARIOS.md). See
[Sample data](SAMPLE_DATA.md).

## 9. Update the documentation

- Visible change: update the User Manual in English **and** Czech, with new
  screenshots if a screen changed.
- API change: update the [API Manual](../api-manual/API_MANUAL.md).
- New setting: update the [configuration reference](../deploy-manual/CONFIGURATION.md).

## 10. Check and open the pull request

Run the checks from [Testing](TESTING.md), then open a pull request with the
template. A visible change needs desktop and mobile screenshots
([Contributing](../../../CONTRIBUTING.md#writing-a-pull-request)).

## Things to keep in mind

- **No SQL outside `persistence/postgres/`, no file access outside `filesystem/`.**
- **Every change is attributed.** Pass the actor through; never write as "nobody".
- **Retained databases exist.** Staging and production keep their data, so
  migrations must work on existing rows and must not delete data unintentionally.
- **Scopes are explicit.** Pick the narrowest scope that fits.
- **Keep it small.** One issue, focused commits, one pull request.
