# Database migrations

How to change the database schema. Migrations are reviewed Python files in
`people-gator-api/alembic/versions/`; they run before the API starts, in
development, PR previews, staging and production.

## Apply and check

From `people-gator-api/`:

```sh
uv run --locked python -m people_gator_api.cli.database migrate   # apply new migrations
uv run --locked python -m people_gator_api.cli.database check     # compare database and code
```

`migrate` waits for PostgreSQL, applies the missing migrations in one locked
transaction and checks the result before committing. The API refuses to start if
the database does not match the code, so a forgotten migration fails early.

## Write a migration

1. Change the tables in `persistence/postgres/models.py`.
2. Create `alembic/versions/d34a021b00NN_<short_name>.py` with the next number.
   Set `revision` to that ID and `down_revision` to the previous one. Copy the
   structure of the latest file.
3. In `upgrade()`, change the schema and fill values for existing rows. In
   `downgrade()`, undo it where that is possible.
4. Run `migrate`, then `check`. `check` compares the database with `models.py`,
   including constraints and triggers, and lists any difference.
5. Add a test in `tests/services/persistence/` for the new behavior.

## Rules

- **Existing data matters.** Staging and production keep their databases. Make
  changes additive where you can and give existing rows a sensible value.
- **Never edit a migration that is already on `main`.** Add a new one instead.
- **Never stamp a revision to skip a migration.** Fix the migration.
- **Back up before migrating retained data** ([Database operations](../deploy-manual/DATABASE_OPERATIONS.md)).
- Write the SQL into the migration itself; do not import application code into it,
  so it keeps working when the code changes later.

## Databases created without migrations

Old development databases were created directly from the models ("bootstrap
mode"). Adopt such a database once, then use `migrate` as usual:

```sh
uv run --locked python -m people_gator_api.cli.database migrate --adopt-bootstrap
```
