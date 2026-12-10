# Operations

This page is for operators who run day-to-day tasks: releasing, redeploying,
retrying, checking status and logs, removing previews and handling a failed
migration.

## Release to production

1. Make sure the commit is on `main` and its CI run passed.
2. Tag it and push the tag:

   ```sh
   git tag v1.2.3 <commit>
   git push origin v1.2.3
   ```

3. Watch the run under **Actions**. The `deploy-release` job deploys the images
   built for that commit. The images are also tagged `v1.2.3` and `latest`, which
   [self-hosted deployments](SELF_HOSTED.md) pull.

If the release needs a database migration, it first saves a database dump in
the release state directory, `backups/<UTC time>-before-<tag>.dump`, with a
`.json` record next to it. Pushing the same tag again does nothing. A moved tag,
or a tag whose commit is not on `main`, is refused. Delete old dumps yourself;
they are never pruned.

## Redeploy or reload staging

Every push to `main` deploys staging and keeps its data. To run staging by hand,
open **Actions → CI → Run workflow**, choose `main` and an `operation`:

| Operation | Use it to |
| --- | --- |
| `update` | Redeploy the current `main` and keep the database |
| `snapshot-init` | Load the latest production backup into a new staging database, once |
| `refresh` | Replace the staging database with the latest production backup |

Or from a terminal:

```sh
gh workflow run ci.yml --ref main -f operation=update
```

`snapshot-init` and `refresh` need the `STAGING_BACKUP_S3_*` settings.
`refresh` also needs `backup_record`: the absolute path of a private (mode 600)
file on the staging host that records your backup of the current staging
database. If loading fails, the current staging database stays active.

## Change a setting

1. Change the variable or secret ([GitHub variables and secrets](GITHUB_SETUP.md)).
2. Redeploy the environment: push to the pull request, run staging `update`, or
   for production run the workflow by hand on the release tag
   (**Run workflow**, choose the tag).

## Retry a failed deploy

1. Open the failed run and read the failed step. `preflight` names a missing or
   invalid setting; fix it first.
2. Rerun the failed jobs: **Re-run failed jobs**, or

   ```sh
   gh run rerun <run-id> --failed
   ```

3. For a preview, you can also push a new commit.

## Check status and logs on a host

Run these as the deployment account, from a checkout of the deployed commit.
Export the same values the deploy job uses, with `DEPLOY_` instead of the
environment prefix:

```sh
export GITHUB_REPOSITORY=DCGM/PeopleGatorApp DEPLOY_HOST=preview.peoplegator.dev
export DEPLOY_DATABASE_URL='postgresql://postgres:SECRET@postgres:5432/postgres'
alias pgd='PYTHONPATH=deploy/people-gator-deploy/src python3 -B -m people_gator_deploy'
pgd pr preflight
pgd pr status --pr 123
pgd pr logs --pr 123 --tail 100
```

| Command | What it does |
| --- | --- |
| `<env> preflight` | Checks settings, Docker, networks and the database; changes nothing |
| `<env> status` | Shows whether it is running and healthy, and which commit and images |
| `<env> check` | Checks the database and the public address; fails when unhealthy |
| `<env> logs [--tail N]` | Prints recent service output (default 200 lines) |
| `<env> start` / `<env> stop` | Starts or stops the same images; data is kept |

`<env>` is `pr`, `staging` or `release`; `pr` commands take `--pr <N>`.
`update`, `cleanup`, `reconcile`, `check` and `deployments` also need a GitHub
token in `GH_TOKEN`; `update` also needs `GH_ACTOR`. `snapshot-init` and
`refresh` need the API's Python environment: run them from `people-gator-api`
with `PYTHONPATH=../deploy/people-gator-deploy/src uv run --locked python -B -m people_gator_deploy …`.

The last failed service output is in `last-error.log` in the environment's state
directory. Never paste these files into public issues or logs. For application
logs and traces, see [Monitoring](MONITORING.md).

Exit codes: `0` success, `1` failure with a message, `2` wrong usage,
`130` cancelled.

## Remove previews

Closing a pull request removes its preview, database and storage. To clean up by
hand:

| Task | Command or action |
| --- | --- |
| Remove all previews of closed pull requests | **Run workflow** on `main` (runs `prune-previews`), or `pgd pr reconcile` |
| Remove one closed pull request's preview | `pgd pr cleanup --pr <N>` |
| Stop all previews but keep their data | `pgd pr stop` |

`cleanup` does nothing while the pull request is still open.

## When a migration fails

There is no automatic database rollback. A failed migration stops the deploy
before the new API starts.

- **Preview:** fix the migration and push. The preview stays stopped until a
  run succeeds.
- **Staging:** fix the migration and push to `main`. If the data is damaged,
  run `refresh` to reload it from production.
- **Production:**
  1. Keep the logs and the backup record the release printed.
  2. Prefer a fix: tag a new release with a corrected migration.
  3. To return to the previous images, if they accept the current schema:

     ```sh
     pgd release recover --backup-record /absolute/path/to/record.json --compatibility-reviewed
     ```

     The record is the release's `.json` backup record (mode 600). It refuses images that reject the current schema; images never undo a
     migration.
  4. Otherwise restore the dump into a new database with `pg_restore` from the
     `pgvector/pgvector:pg18` image, check it, then point
     `PRODUCTION_DATABASE_URL` at it. See
     [Database operations](DATABASE_OPERATIONS.md#back-up-and-restore).

To run a pending production migration on its own, with a backup first:

```sh
pgd release database-migrate
```
