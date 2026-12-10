# Database operations

This page is for operators who look after a database with real data: migrating
it, running the API container commands, backing up and restoring, and repairing
data safely.

## Migrate a database

The production API never changes the schema while it runs. At start it checks
the schema and exits if anything is wrong. Schema changes come only from
migrations, run as a separate job:

1. Back up the database and check that the backup restores.
2. Run **one** migration job with the migration role (`migrate`).
3. Check the result with the runtime role (`check`).
4. Start or roll out the API.

The CI deployments and `compose.prod.yaml` follow these steps for you.

Rules:

- Never run `migrate` in every API replica or in parallel jobs.
- During a rolling update, a migration must still work with the old API.
- Never stamp the migration history by hand, and never stamp an empty database.
- There is no automatic rollback. Fix forward or restore a backup.

`check` verifies the migration revision, the extensions `vector`, `pg_trgm` and
`unaccent`, the helper function `demo_unaccent(text)`, and that tables, columns,
types, keys and indexes match the code. It runs read-only and never changes
anything. It does not check privileges, function bodies or per-model face
search indexes.

### Adopt a bootstrap database

A database made in development `bootstrap` mode has tables but no migration
history. Do not run the normal migration over it. Back it up, then adopt it with
the migration role and check it with the runtime role:

```sh
docker run --rm --network production --env-file migration.env \
  people-gator-api:release migrate --adopt-bootstrap
docker run --rm --network production --env-file runtime.env people-gator-api:release check
```

It accepts only known complete snapshots. If it rejects the schema, investigate
and write a reviewed repair; do not stamp the head revision.

## Container entry points

The production API image runs these commands. Each one forces debug and reload
off and uses `validate` schema mode.

| Command | What it does |
| --- | --- |
| `api` (default) | Waits for the database (60 seconds by default), checks the schema, then serves requests |
| `migrate [--adopt-bootstrap]` | Waits for the database, runs `alembic upgrade head`, then checks the result; does not start the API |
| `check [--schema-only]` | Checks the schema; `--schema-only` skips the revision history check |
| `seed` | Adds synthetic demo data; only for previews and demos, never for real data |

From `people-gator-api` on a workstation, the same check is
`uv run --locked python -m people_gator_api.cli.database check`.

## Database roles

| Role | Needs |
| --- | --- |
| Migration | Owner of the schema; creates tables, extensions and indexes |
| Runtime (API) | `USAGE` on the schema, read and write on tables, `SELECT` on `alembic_version`, `EXECUTE` on the helper function |

Registering a face model creates a search index for it, which needs owner
rights. With a restricted runtime role, register models with an admin process
before serving traffic.

## Back up and restore

| Backup | Made by | Stored in |
| --- | --- | --- |
| Release dump | Every production release that migrates | `backups/` in the release state directory on the host |
| Dated backup | The backup worker (`publish` or a daily schedule) | S3, for example `peoplegator-db-backup/production/db-backups/` |

**The backup worker requires PostgreSQL 16 client tools.** `pg_dump` 16 cannot
dump a newer server, so the source database must run PostgreSQL 16. The shared
[`deploy/infrastructure`](../../../deploy/infrastructure/compose.yaml) server
runs PostgreSQL 18; there, rely on the release dumps. Backups hold the database
only, not media, users or keys; back up the storage separately.

### Publish a backup

1. Build the worker from the repository root:

   ```sh
   docker build -f deploy/backup/Dockerfile -t people-gator-backup .
   ```

2. Copy [`publisher.example.json`](../../../deploy/backup/publisher.example.json)
   to a private file, `chmod 600` it, and fill in every value: the database, a
   read-only database user, the S3 bucket and publisher keys, and the
   application's Git revision. Use `sslmode: verify-full` for a remote database
   and `sslmode: disable` only for a local unencrypted one.
3. Run it on the database's Docker network:

   ```sh
   docker run --rm -i --read-only --cap-drop ALL --security-opt no-new-privileges \
     --network <source database network> \
     --tmpfs /tmp:size=2g,mode=1777 --log-driver none \
     people-gator-backup publish --config - < /private/publisher.json
   ```

The archive is named after the UTC date:
`production/db-backups/peoplegator-prod-YYYY-MM-DD.dump`. It is never
overwritten, so a second run on the same day fails. Make `/tmp` large enough
for the whole compressed archive.

### Schedule daily backups

The backup agent runs `publish` every day (default `02:00` UTC) and retries on
failure. For production, from the repository root:

```sh
docker compose --project-directory . -p people-gator-production-backup \
  -f deploy/backup/compose.agent.yaml --profile backups up -d --build backup-agent
```

Set `BACKUP_PUBLISHER_CONFIG` (private file path), `BACKUP_DATABASE_NETWORK`
and `BACKUP_AT_UTC` before the command. Other settings: `BACKUP_RETRY_SECONDS`
(300), `BACKUP_TEMP_SIZE` (`2g`), `BACKUP_RUN_UID` and `BACKUP_RUN_GID` (0,
which is your own user on rootless Docker). For the live preview host, add
`-f compose.live-preview.yaml` before the agent file and omit `-p`.

To run one backup by hand, stop the agent, run it once, then start it again:

```sh
a="-f compose.live-preview.yaml -f deploy/backup/compose.agent.yaml --profile backups"
docker compose $a stop backup-agent
docker compose $a run --rm --no-deps backup-agent \
  publish --config /run/backup-publisher.json --lock-file /state/agent/controller.lock
docker compose $a up -d --no-deps backup-agent
```

After you replace the config file, recreate the agent with
`up -d --no-deps --force-recreate backup-agent`.

### Restore into a new database

Restore never touches an existing database. It creates a new one.

1. Create a login role to own the new database, without superuser or
   role-creation rights.
2. Copy [`restore.example.json`](../../../deploy/backup/restore.example.json) to
   a private file (mode 600). Fill in a provisioning connection that can create
   databases and extensions, the S3 restore reader keys, and the new database
   name and owner.
3. With PostgreSQL 16 client tools and the API's Python environment, run:

   ```sh
   mkdir -m 700 /private/recovery-reports
   python -m people_gator_api.backup restore --config /private/restore.json \
     --report /private/recovery-reports/recovery-2026-10-16.json
   ```

   It picks the newest dated archive. To choose one, add
   `--exact-key production/db-backups/peoplegator-prod-YYYY-MM-DD.dump`.
4. Run `check` (and `migrate` if needed) against the new database, and check that
   the media storage matches. Then point the deployment at it.

A damaged newest archive fails the restore; there is no fallback to an older
one. If a restore fails, it drops only the database it created. Staging's
`snapshot-init` and `refresh` use the same archives
([Operations](OPERATIONS.md#redeploy-or-reload-staging)).

## Repair data safely

There is no general repair tool. Treat every repair as a reviewed change.

1. Record the database, storage, application revision, affected IDs and the
   expected rule.
2. Back up the database and storage, and test the restore.
3. Collect evidence read-only: `check`, a read-only SQL session
   (`BEGIN READ ONLY;`) or a browse-only API account.
4. Reproduce the problem on a copy. Write a dry-run report and review it.
5. Make the change through the API or the repository code, as a real user or
   actor. Use a reviewed migration for schema changes or backfills.
6. Repeat the audit, run `check` and compare the results.

Never invent past users, times or verifications. Never disable checks, stamp
the revision or recreate tables to make a check pass. Unassigned faces and
empty last-touched times are valid, not errors. Preview cleanup and the seed
are not repair tools.

## Reference

### Backup storage identities

| Identity | Bucket | Allowed operations |
| --- | --- | --- |
| Backup publisher | `peoplegator-db-backup` | List, read and write under the prefix; abort multipart uploads; no deletes |
| Restore reader | `peoplegator-db-backup` | List, read and read versions under the prefix only |
| Application storage | for example `peoplegator-staging` | Application access only; no access to the backup bucket |

Policy examples are in [`deploy/backup/`](../../../deploy/backup/)
(`*-policy.example.json`). Keep backup keys out of the root `.env` and out of
the API's settings.

### Publication rules

- The archive is PostgreSQL custom format and must pass `pg_restore --list`
  before upload. Its S3 metadata holds `sha256` and `application-revision`.
- The upload uses `If-None-Match: *`. The S3 provider must support conditional
  writes; keep dated archives immutable.
- If an upload fails or times out, check whether the dated key already exists
  before you retry.
- Set a lifecycle rule that removes incomplete multipart uploads.
- One archive can be at most 625 GiB (10,000 parts of 64 MiB).
