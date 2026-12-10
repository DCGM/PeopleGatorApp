# Deployment entry points

PR previews, staging from `main` and tagged releases are deploy jobs of the
single [CI workflow](../../../.github/workflows/ci.yml). Each job runs the
[`people-gator-deploy`](DEPLOYMENT_UTILITY.md) utility from its own
checkout, configured by a short list of repository variables and secrets per
environment ([`GITHUB-SETUP.md`](GITHUB_SETUP.md)); nothing is installed on the
hosts beyond the shared PostgreSQL/Traefik stack and the runners.
Staging runs at `https://staging.peoplegator.dev`, releases at
`https://peoplegator.dev` and previews at `https://pr-<N>.<PREVIEW_HOST>`.
PR previews use the automatic synthetic seed; staging retains its own
original-data database snapshot with storage managed externally; releases run
the tested tagged images against real, operator-provided data.

Use [Deployment](DEPLOYMENT.md) for workflow selection, image build/start
order, configuration and CI/CD. Use [Development](../developer-manual/DEVELOPMENT.md) for local
Compose Watch or native API/Vite development.

| Files | Role |
| --- | --- |
| [`../compose.dev.yaml`](../../../compose.dev.yaml) | Local Traefik, PostgreSQL, API and frontend with reload |
| [`../compose.live-preview.yaml`](../../../compose.live-preview.yaml) | Older developer-managed preview host; external Traefik/S3 dependencies; not deployed by CI |
| [`../compose.prod.yaml`](../../../compose.prod.yaml), [`prod/example.env`](../../../deploy/prod/example.env) | Self-contained production stack with bundled PostgreSQL for a manually operated host |
| [`../.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) | Tests, images, the wiki build/publication and the preview/staging/release deploy jobs |
| [`../.github/actions/deploy-tools`](../../../.github/actions/deploy-tools/action.yml) | Installs the utility into the job's temporary directory |
| [`GITHUB-SETUP.md`](GITHUB_SETUP.md) | The configuration variables and secrets, the hosts and the conventions |
| [`infrastructure/`](../../../deploy/infrastructure/compose.yaml) | Operator-run shared PostgreSQL and Traefik for previews and staging; the deploy jobs only check it |
| [`runner/install.sh`](../../../deploy/runner/install.sh) | Installs a self-hosted runner as a lingering `systemctl --user` service with the guard |
| [`runner/job-started.sh`](../../../deploy/runner/job-started.sh) | Self-hosted runner hook admitting only this repository's events for the runner's environment |
| [`people-gator-deploy/`](DEPLOYMENT_UTILITY.md) | Package, CLI, lifecycle operations and recovery |
| [`people-gator-deploy/HOSTS.md`](HOST_PREREQUISITES.md) | Docker, networks, shared PostgreSQL, runners and account isolation |
| [`people-gator-deploy/src/people_gator_deploy/assets/`](../../../deploy/people-gator-deploy/src/people_gator_deploy/assets/) | Frontend + backend Compose stacks for PR previews, staging and production releases |
| [`backup/README.md`](DATABASE_BACKUPS.md) | Independent PostgreSQL backup publisher, restore loader and opt-in scheduled agent |

A pull request deploys its preview with the deploy code of its own branch, so a
broken deploy change only breaks that PR's preview; staging always uses `main`
and releases use the tagged commit. Fork pull requests are only tested.
The shared infrastructure is started and upgraded by an operator with plain
Docker Compose; the utility checks it and never installs anything.
Keep secrets in the GitHub Environments and host state directories, never in
Git or public logs, and verify backup/restore before migrations on retained
data.
