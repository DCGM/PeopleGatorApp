# First-time setup

This page is for operators who set up deployment hosts, runners and GitHub once,
before CI can deploy previews, staging and production.

## Steps

1. **Prepare each host.** You need Linux x86-64, Docker Engine with Compose
   v2.32 or newer, Python 3.11 or newer with `venv`, Git, and outbound access
   to GitHub, GHCR (`ghcr.io`) and the Python package index.
2. **Create a deployment account** with its own rootless Docker. Deployment
   secrets then stay out of personal accounts. As an administrator:

   ```sh
   sudo useradd --create-home --shell /bin/bash gator-deploy
   sudo usermod --add-subuids 231072-296607 --add-subgids 231072-296607 gator-deploy
   sudo loginctl enable-linger gator-deploy
   sudo sysctl -w net.ipv4.ip_unprivileged_port_start=80  # persist in /etc/sysctl.d
   ```

   Never add this account to the `docker` group; that grants root. Open a login
   session (`sudo machinectl shell gator-deploy@`; plain `su` has no systemd
   session), then run `dockerd-rootless-setuptool.sh install` and
   `docker context use rootless`. Run every later step as this account.
3. **Start the shared PostgreSQL and Traefik stack**
   ([`deploy/infrastructure`](../../../deploy/infrastructure/compose.yaml)).
   This command copies the stack into `~/peoplegator-infra`, creates private
   settings files on the first run and starts it:

   ```sh
   ref=main; d=~/peoplegator-infra; t=$(mktemp -d) && git clone -q --depth 1 --branch $ref https://github.com/DCGM/PeopleGatorApp.git $t && install -d -m 700 $d && cp $t/deploy/infrastructure/compose.yaml $t/deploy/infrastructure/example.env $t/deploy/infrastructure/traefik.example.yaml $d/ && rm -rf $t && { [ -f $d/infra.env ] || { sed -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(openssl rand -hex 32)|" -e "s|^PGADMIN_PASSWORD=.*|PGADMIN_PASSWORD=$(openssl rand -hex 16)|" -e "s|^TRAEFIK_CONFIG=.*|TRAEFIK_CONFIG=$d/traefik.yaml|" -e "s|^DOCKER_SOCKET=.*|DOCKER_SOCKET=$(docker context inspect -f "{{.Endpoints.docker.Host}}" | sed "s|^unix://||")|" $d/example.env > $d/infra.env && for k in HTTPS_PORT TRAEFIK_DASHBOARD_HOST PGADMIN_HOST COMPOSE_PROFILES; do v=$(printenv $k) && sed -i "s|^#* *$k=.*|$k=$v|" $d/infra.env || true; done; }; } && chmod 600 $d/infra.env && { [ -f $d/traefik.yaml ] || cp $d/traefik.example.yaml $d/traefik.yaml; } && { [ -f $d/dashboard.users ] || { p=$(openssl rand -hex 12); printf "admin:%s\n" "$(openssl passwd -apr1 $p)" > $d/dashboard.users && chmod 600 $d/dashboard.users && echo "Traefik dashboard login: admin / $p"; }; } && docker compose -f $d/compose.yaml --env-file $d/infra.env up -d --wait --remove-orphans
   ```

   Set the ACME e-mail in `~/peoplegator-infra/traefik.yaml`, then run the
   command again. Reruns update `compose.yaml` and keep your files, passwords,
   certificates and data. The stack is described in
   [Shared stack files](#shared-stack-files).
4. **Point DNS and HTTPS at Traefik.** Point `*.<preview host>`, the staging host
   and the production host at the public entry. The preview wildcard does not
   cover staging. Traefik gets a Let's Encrypt certificate per host name through
   the TLS-ALPN-01 challenge, which must reach it on public port 443. Expose
   Traefik there directly, or forward the TLS stream unchanged from an edge proxy
   (a TCP router with `tls.passthrough`) to `HTTPS_PORT`. An edge proxy that ends
   TLS itself breaks certificates.
5. **Optional: an OpenTelemetry collector.** If you want logs, traces and metrics,
   run an OTLP HTTP collector on a Docker network named `logging`. See
   [Monitoring](MONITORING.md).
6. **Install the self-hosted runner.** Take a registration token from
   **Settings → Actions → Runners → New self-hosted runner** (valid for one
   hour), then run:

   ```sh
   ref=main; t=$(mktemp -d) && git clone -q --depth 1 --branch $ref https://github.com/DCGM/PeopleGatorApp.git $t && RUNNER_TOKEN=<token> $t/deploy/runner/install.sh preview,staging; rm -rf $t
   ```

   Use `preview` alone when staging has its own account (see below), and
   `release` on the production host. The script installs the runner as a
   `systemctl --user` service named `github-runner@<name>`, with the
   job-started guard. Rerun it without a token to update the guard and service.
7. **Configure GitHub.**
   - Create the environments `staging` (allow `main` only) and `production`
     (allow `v*` tags only) under **Settings → Environments**.
   - Under **Settings → Actions → General**, require approval of fork pull
     request workflows for all outside contributors.
   - Protect `v*` tags with a ruleset.
   - If the `peoplegatorapp-frontend` and `peoplegatorapp-backend` packages are
     private, give the repository's Actions access to them.
8. **Set the variables and secrets** of each environment, as listed in
   [GitHub variables and secrets](GITHUB_SETUP.md).
9. **Upload user accounts** for staging and production
   ([Logins](GITHUB_SETUP.md#logins)). Until then nobody can sign in.
10. **Deploy.** Open a pull request or push to `main`. If a setting is missing,
    the deploy job's `preflight` step names it. Each success appears under the
    repository's **Deployments**.

## Staging on its own account

The shared stack uses fixed names (`postgres`, `db`, `web`), so one Docker daemon
runs one copy. To run staging next to previews on the same machine, give it a
second account:

1. As root: `useradd -m peoplegator-staging && loginctl enable-linger peoplegator-staging`.
   In a login session (`sudo machinectl shell peoplegator-staging@`), install
   rootless Docker and run `docker context use rootless`.
2. Export the staging values, then run the stack command from step 3:

   ```sh
   export HTTPS_PORT=2443 TRAEFIK_DASHBOARD_HOST=traefik-staging.peoplegator.dev PGADMIN_HOST=pgadmin-staging.peoplegator.dev COMPOSE_PROFILES=pgadmin
   ```

3. Point `staging.peoplegator.dev`, `traefik-staging.peoplegator.dev` and
   `pgadmin-staging.peoplegator.dev` at the public entry. On the edge proxy,
   route them with `tls.passthrough` to `<host IP>:2443`, not `localhost`. The
   edge entry point needs `allowACMEByPass: true`.
4. Install a runner as this account with the label `staging` (step 6).
5. Store the database URL in the `staging` environment without printing it:

   ```sh
   R=DCGM/PeopleGatorApp
   ssh peoplegator-staging@<host> '. ~/peoplegator-infra/infra.env; printf "postgresql://%s:%s@postgres:5432/postgres" "$POSTGRES_USER" "$POSTGRES_PASSWORD"' | gh secret set STAGING_DATABASE_URL --env staging -R $R
   gh secret set STAGING_S3_ACCESS_KEY_ID --env staging -R $R
   gh secret set STAGING_S3_SECRET_ACCESS_KEY --env staging -R $R
   ```

The first staging deploy creates an empty database. Later deploys migrate it.
To load production data instead, see [Operations](OPERATIONS.md#redeploy-or-reload-staging).

## Production host

Production needs:

- a PostgreSQL server with pgvector that joins the Docker network `db` (the
  shared stack provides one), with the application role from
  `PRODUCTION_DATABASE_URL` and, optionally, a separate migration role;
- a private S3 bucket for media, users, API keys and login keys, kept across
  releases;
- free disk space in the state directory's `backups/` folder for the database
  dump that each migrating release takes.

## Shared stack files

| File in `~/peoplegator-infra` | Contents |
| --- | --- |
| `infra.env` | PostgreSQL user and generated password, `HTTPS_PORT`, Traefik settings, Docker socket, optional pgAdmin (`COMPOSE_PROFILES=pgadmin`) |
| `traefik.yaml` | HTTPS-only `websecure` entry point, dashboard, Docker provider and the `letsencrypt` resolver |
| `dashboard.users` | Traefik dashboard login (`admin`, password printed once on the first run) |

PostgreSQL 18 with pgvector runs as `postgres` on the internal `db` network,
with no published port. The preview and staging database URL is
`postgresql://<POSTGRES_USER>:<POSTGRES_PASSWORD>@postgres:5432/postgres`.
Back up `infra.env` together with the `peoplegator-infra_postgres-data` volume.
For a database shell, run `docker exec -it postgres psql -U <POSTGRES_USER>`.

Rootless Docker needs `net.ipv4.ip_unprivileged_port_start` at or below
`HTTPS_PORT` when it is under 1024. Let's Encrypt allows 50 new certificates
per week per domain; test with its staging CA (`caServer` in `traefik.yaml`)
first and delete the `traefik-acme` volume when you switch.

To manage a runner, use `systemctl --user status github-runner@<name>` and
`journalctl --user -u github-runner@<name>`. To remove one, run
`systemctl --user disable --now github-runner@<name>`, then
`~/actions-runner/<name>/config.sh remove --token <token>`, and delete
`~/actions-runner/<name>`.
