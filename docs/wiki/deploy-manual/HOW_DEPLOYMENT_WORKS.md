# Previews and releases (CI/CD)

How the project's own CI deploys pull request previews, staging and production
releases: which jobs run, where they run and in what order a deployment happens.
You need this only for the project's servers; your own installation uses
[Self-hosted deployment](SELF_HOSTED.md).

## CI/CD deployments

| Environment | Deployed when | Address | Deployed by |
| --- | --- | --- | --- |
| PR preview | A pull request from this repository is opened or updated; removed when it closes | `https://pr-<N>.<PREVIEW_HOST>` | `people-gator-deploy pr`, with its own synthetic database and storage per pull request |
| Staging | Every successful build of `main`; manual runs on `main` choose `update`, `snapshot-init` or `refresh` | `https://staging.peoplegator.dev` | `people-gator-deploy staging`, on a database that is kept between deploys |
| Production | A `v*` tag on a tested `main` commit | `https://peoplegator.dev` | `people-gator-deploy release`, with the production release stack |

Pull requests from forks are tested and built, but never deployed.

## One workflow

Everything runs in one GitHub Actions workflow,
[`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml). It starts on a
pull request, a push to `main`, a push of a `v*` tag, a manual run and a daily
schedule.

| Job | Runs on | What it does |
| --- | --- | --- |
| `frontend` | GitHub-hosted | Type-checks and tests the Vue app |
| `backend` | GitHub-hosted | Runs the API tests against PostgreSQL, a migrate-and-seed smoke test and the deploy utility's tests |
| `images` | GitHub-hosted | Builds the frontend and API images; for events from this repository, pushes them to GHCR as `sha-<commit>`, and for a `v*` tag also as that version and `latest` |
| `wiki`, `publish-wiki` | GitHub-hosted | Checks the wiki build; on pushes to `main`, publishes it |
| `deploy-preview` | `people-gator-preview` | `pr preflight`, then `pr update --pr <N> --sha <commit>` |
| `remove-preview` | `people-gator-preview` | `pr cleanup --pr <N>` when a pull request closes |
| `deploy-staging` | `people-gator-staging` | `staging preflight`, then `staging update` (or the manual `operation`) |
| `prune-previews` | `people-gator-preview` | `pr reconcile`: removes previews of closed pull requests; runs after a staging deploy, daily and on manual runs |
| `deploy-release` | `people-gator-release` | `release preflight`, then `release update --tag <tag> --sha <commit>` |

Deploy jobs start only after `images` succeeds in the same run.

## Self-hosted runners

The deploy jobs run on self-hosted runners on the deployment hosts. Each runner
has a label that selects its jobs. A **job-started guard**
([`deploy/runner/job-started.sh`](../../../deploy/runner/job-started.sh)) runs
before every job and refuses anything that is not allowed for that runner:

| Runner label | Accepts |
| --- | --- |
| `people-gator-preview` | Pull requests from this repository, and `main` (for pruning) |
| `people-gator-staging` | `main` |
| `people-gator-release` | `v*` tags whose commit is on `main` |

The guard refuses pull requests from forks, whatever the workflow file says.

## The deploy utility

Each deploy job checks out the commit it deploys and installs the
`people-gator-deploy` utility from that checkout. A pull request therefore
deploys with its own branch's deploy code. Staging uses `main` and a release
uses the tagged commit.

The job passes the environment's GitHub variables and secrets
(`PREVIEW_*`, `STAGING_*` or `PRODUCTION_*`, see
[GitHub variables and secrets](GITHUB_SETUP.md)) to the utility. The utility
writes private settings files into the environment's state directory on the
host, `~/.local/opt/people-gator-deploy/state/<pr|staging|release>`.

The utility installs nothing on the host. It only checks that Docker, the
shared PostgreSQL and Traefik stack and the Docker networks are up. If something
is missing, `preflight` fails and names the variable or network to fix.

The utility deploys only images built from the tested commit. It checks the
image's revision label and starts it by its digest. An older workflow run never
replaces a newer deployment.

## Order of a deploy

| Environment | Steps |
| --- | --- |
| PR preview | Stop old containers → prepare storage → migrate the database → seed demo data → start API and frontend → health check |
| Staging | Migrate the database → check the schema → start API and frontend → health check |
| Production | Back up the database if a migration is pending → migrate → check the schema → start API and frontend → health check |

The final health check calls the public `https://<host>` address through
Traefik. A deploy succeeds only when that check passes. Expect a short outage
while the API restarts.

Each environment runs one deploy at a time. A new run waits; it never cancels a
deploy that has started.

## When a deploy fails

- The job fails and the run shows the error. Secret values are never printed.
- The service output is saved on the host in the environment's private
  `last-error.log`.
- A failed migration or seed leaves a preview stopped until a later run
  succeeds.
- There is no automatic database rollback. Fix forward, or restore a backup.
  See [Operations](OPERATIONS.md#when-a-migration-fails).

## GitHub Deployments and preview removal

Each deploy job is recorded under the repository's **Deployments** with the
environment's address. After a success, older deployments of the same
environment (for previews, of the same pull request) are set inactive.

When a pull request closes, `remove-preview` deletes its containers, storage,
database and database role. The daily and post-staging prune repeats this for
any preview whose pull request is closed. The shared PostgreSQL and
Traefik keep running.
