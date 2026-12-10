# Configuration (GitHub variables and secrets)

This page is for operators who configure the CI deployments: it lists every
GitHub variable and secret, the login accounts and the fixed conventions.

Each environment has a short list of repository **variables** and **secrets**
(**Settings → Secrets and variables → Actions**). Their names start with
`PREVIEW_`, `STAGING_` or `PRODUCTION_`. Everything else is a fixed
[convention](#conventions).

Where to store secrets:

- `STAGING_*` secrets go in the `staging` environment and `PRODUCTION_*` secrets
  in the `production` environment (**Settings → Environments**, or
  `gh secret set … --env`). Pull request workflows cannot read them.
- `PREVIEW_*` secrets are repository secrets.
- Variables are repository variables.

## Variables and secrets

| Name (after the prefix) | Kind | Preview | Staging | Production | Meaning |
| --- | --- | --- | --- | --- | --- |
| `HOST` | variable | required | required | required | Hostname; previews run at `https://pr-<N>.<HOST>` |
| `DATABASE_URL` | secret | required | required | required | `postgresql://user:password@host:5432/db`; the shared server's admin URL for previews/staging (each gets its own databases), the application role for production |
| `MIGRATION_DATABASE_URL` | secret | | | optional | A separate migration role; defaults to `DATABASE_URL` |
| `STORAGE_DIR` | variable | optional | | | Media directory inside the container on a Docker volume (default `/data`) |
| `S3_BUCKET`, `S3_REGION` | variable | optional | required | required | S3 media storage (previews use the volume unless set) |
| `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | secret | with `S3_*` | required | required | |
| `S3_ENDPOINT_URL` | variable | optional | optional | optional | For non-AWS S3 |
| `BACKUP_S3_BUCKET`, `BACKUP_S3_PREFIX`, `BACKUP_S3_REGION`, `BACKUP_S3_ENDPOINT_URL` | variable | | optional | | Read-only bucket of production dumps for `snapshot-init` / `refresh` |
| `BACKUP_S3_ACCESS_KEY_ID`, `BACKUP_S3_SECRET_ACCESS_KEY` | secret | | with `BACKUP_S3_*` | | |
| `OTEL_ENDPOINT` | variable | optional | optional | optional | OTLP HTTP collector on the `logging` network, for example `http://lgtm:4318`; the backend sends logs, traces and metrics there |
| `OTEL_HEADERS` | secret | optional | optional | optional | `Authorization=Basic …` if the collector needs it |
| `RUM_CLIENT_TOKEN` | secret | optional | optional | optional | Enables browser RUM |
| `RUM_SITE` | variable | optional | optional | optional | RUM site, default `openobserve.capturemyhand.com` |
| `USERS_JSON` | secret | optional | | | Preview login accounts in the format of `people-gator-api/example.users.json`; that file (`test` / `test`) is the default. Previews open as `test` without the login page while it exists |
| `PUBLIC_LOGIN` | variable | | optional | optional | `{"username": "…", "password": "…"}` of a `users.json` account the app opens as without the login page ([Logins](#logins)). Served to every browser |

Leave out `OTEL_*` or `RUM_*` to keep that feature off. If a value is missing or
invalid, the deploy job's `preflight` step fails and names it.

## Example

Staging runs at `staging.peoplegator.dev` and production at `peoplegator.dev`.
The production values below are placeholders. Replace `SECRET`, `KEY` and the
other upper-case values with your own.

```sh
gh variable set PREVIEW_HOST --body preview.peoplegator.dev
gh secret set PREVIEW_DATABASE_URL --body 'postgresql://postgres:SECRET@postgres:5432/postgres'
gh variable set PREVIEW_OTEL_ENDPOINT --body http://lgtm:4318
gh secret set PREVIEW_RUM_CLIENT_TOKEN --body RUM_TOKEN

gh variable set STAGING_HOST --body staging.peoplegator.dev
gh secret set STAGING_DATABASE_URL --env staging --body 'postgresql://postgres:SECRET@postgres:5432/postgres'
gh variable set STAGING_S3_BUCKET --body peoplegator-staging
gh variable set STAGING_S3_REGION --body us-east-1
gh variable set STAGING_S3_ENDPOINT_URL --body https://s3.example.org
gh secret set STAGING_S3_ACCESS_KEY_ID --env staging --body KEY
gh secret set STAGING_S3_SECRET_ACCESS_KEY --env staging --body SECRET
gh variable set STAGING_BACKUP_S3_BUCKET --body peoplegator-db-backup
gh variable set STAGING_BACKUP_S3_PREFIX --body production/db-backups/
gh variable set STAGING_BACKUP_S3_REGION --body us-east-1
gh variable set STAGING_BACKUP_S3_ENDPOINT_URL --body https://s3.example.org
gh secret set STAGING_BACKUP_S3_ACCESS_KEY_ID --env staging --body READ_ONLY_KEY
gh secret set STAGING_BACKUP_S3_SECRET_ACCESS_KEY --env staging --body READ_ONLY_SECRET
gh variable set STAGING_OTEL_ENDPOINT --body http://lgtm:4318

gh variable set PRODUCTION_HOST --body people.example.org
gh secret set PRODUCTION_DATABASE_URL --env production --body 'postgresql://people_gator:SECRET@postgres:5432/people_gator'
gh variable set PRODUCTION_S3_BUCKET --body peoplegator
gh variable set PRODUCTION_S3_REGION --body us-east-1
gh secret set PRODUCTION_S3_ACCESS_KEY_ID --env production --body KEY
gh secret set PRODUCTION_S3_SECRET_ACCESS_KEY --env production --body SECRET
gh variable set PRODUCTION_OTEL_ENDPOINT --body http://lgtm:4318
gh secret set PRODUCTION_OTEL_HEADERS --env production --body 'Authorization=Basic BASE64'
gh variable set PRODUCTION_PUBLIC_LOGIN --body '{"username": "guest", "password": "GUEST_PASSWORD"}'
```

To change a value later, set it again and redeploy the environment
([Operations](OPERATIONS.md#change-a-setting)).

## Logins

Every environment signs users in on the app's login page. Accounts are read from
`peoplegator_api/users.json` in the environment's storage. Each entry holds an
Argon2 password hash and the account's scopes, as in
`people-gator-api/example.users.json`.

| Environment | Accounts come from | The app opens without the login page as |
| --- | --- | --- |
| Preview | `PREVIEW_USERS_JSON`, or by default the example file (`test` / `test`) | `test`, if that account exists |
| Staging | `users.json` that you upload to `STAGING_S3_BUCKET` | The account in `STAGING_PUBLIC_LOGIN`, if set |
| Production | `users.json` that you upload to `PRODUCTION_S3_BUCKET` | The account in `PRODUCTION_PUBLIC_LOGIN`, if set |

To add or change a staging or production account:

1. Hash the password. In `people-gator-api`:

   ```sh
   uv run python -c 'import argon2,getpass; print(argon2.PasswordHasher().hash(getpass.getpass()))'
   ```

2. Put the hash and scopes into your `users.json`. Never upload the example's
   `test` account.
3. Upload the file:

   ```sh
   aws s3 cp users.json s3://<bucket>/peoplegator_api/users.json --endpoint-url <S3_ENDPOINT_URL>
   ```

Changes apply at the next sign-in, without a redeploy. Keep
`peoplegator_api/jwks.json` next to it: deleting it signs everyone out.

`PUBLIC_LOGIN` lets anyone use the app without signing in. Its password is sent
to every browser, so give that account only the scopes anyone may use, such as
`people-gator:browse` for read-only access. A change to the variable applies with
the next deploy. To close guest access at once, remove the account from
`users.json`; tokens already issued expire within two hours.

## Conventions

| Fixed by the deployment | Value |
| --- | --- |
| Docker daemon | the runner account's current context |
| Networks | `web` (Traefik), `db` (PostgreSQL), `logging` (collector, only with `OTEL_ENDPOINT`) |
| Compose projects | `people-gator-pr-<N>`, `people-gator-staging`, `people-gator-release` |
| State and generated files | `~/.local/opt/people-gator-deploy/state/<pr\|staging\|release>` on the host |
| TLS | HTTPS only on Traefik's `websecure` entry point; certificates from its ACME resolver |
| Login tokens and CORS | issuer `https://<HOST>`, audience `<HOST>` |
| Images | `ghcr.io/<repo>-frontend` and `-backend`, tag `sha-<commit>` |
