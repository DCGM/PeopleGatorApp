# Self-hosted deployment

Run PeopleGatorApp on your own server with Docker Compose. This is the main way to
install it; you need no GitHub CI or self-hosted runners.

## What you need

- A Linux server with Docker and Docker Compose.
- A domain name pointing to the server.
- [Traefik](https://doc.traefik.io/traefik/) on the server, attached to a Docker
  network (default `web`), with HTTPS certificates (default resolver
  `tlschallenge`).
- Somewhere to build the images: the server itself or a build machine with access
  to an image registry.

## The Compose stack

[`compose.prod.yaml`](../../../compose.prod.yaml) runs the API, the frontend and
a PostgreSQL 16 database with pgvector. Traefik is not included: the stack joins
your Traefik's Docker network and adds router labels.

On start, the services run in this order:

1. `db` starts and becomes healthy.
2. `storage-init` prepares the storage volume and, if `USERS_FILE` is set,
   checks that file and writes it to the storage.
3. `migrate` updates the database schema once. If it fails, the API does not
   start.
4. `backend` (the API) starts and becomes healthy.
5. `frontend` starts.

Running `up -d` again repeats the migration safely and keeps the
`postgres-data` and `api-data` volumes.

## Deploy

1. Copy [`deploy/prod/example.env`](../../../deploy/prod/example.env) to
   `deploy/prod/<env>.env` (Git ignores it). Set at least `APP_HOST`,
   `POSTGRES_PASSWORD`, `IMAGE_REGISTRY`, `IMAGE_TAG` and `TRAEFIK_NETWORK`.
2. Create a users file in the format of `people-gator-api/example.users.json`
   and set `USERS_FILE` to it (see [Logins](GITHUB_SETUP.md#logins) for hashing
   passwords).
3. Build and push the images once, on a build host:

   ```sh
   f="-f compose.prod.yaml --env-file deploy/prod/<env>.env"
   docker compose $f build && docker compose $f push
   ```

4. Pull and start them on the target host:

   ```sh
   f="-f compose.prod.yaml --env-file deploy/prod/<env>.env"
   docker compose $f pull && docker compose $f up -d --no-build --wait
   ```

5. Open `https://<APP_HOST>` and sign in.

The frontend is built for same-origin routing, so one image tag serves every
environment.

## Update to a new version

1. Check out the new version and set a new `IMAGE_TAG` in your env file.
2. Back up the database ([Database operations](DATABASE_OPERATIONS.md#back-up-and-restore)).
3. Build and push, then pull and start, as in steps 3 and 4 above. The `migrate`
   service updates the database before the new API starts.

## Settings

| Variable | Purpose (default) |
| --- | --- |
| `APP_NAME` | Compose project and Traefik router prefix; unique per environment on a host (`people-gator`) |
| `APP_HOST`, `APP_SCHEME` | Public host name (required) and scheme (`https`); also set CORS and login token issuer and audience |
| `IMAGE_REGISTRY`, `IMAGE_TAG`, `COMMIT_SHA` | Images `<registry>/people-gator-api:<tag>` and `<registry>/people-gator-app:<tag>`; tag and commit are reported as version and commit |
| `DEPLOY_ENVIRONMENT` | Reported environment name (`production`) |
| `TRAEFIK_NETWORK`, `TRAEFIK_ENTRYPOINT` | Traefik's Docker network (`web`) and entry point (`websecure`) |
| `TRAEFIK_TLS`, `TRAEFIK_CERTRESOLVER` | Router TLS (`true`) and certificate resolver (`tlschallenge`); use `false` and empty for HTTP only |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_IMAGE` | Bundled database (`people_gator`, `pgvector/pgvector:pg16`); password required |
| `USERS_FILE` | Users file written to storage on every start; empty keeps the stored file |
| `API_STORAGE` | Storage JSON; default is local `/data` in the `api-data` volume; set an S3 object instead |
| `API_ENV_FILE` | Optional file with more `PEOPLE_GATOR_API__*` settings, such as telemetry or translation ([API settings](CONFIGURATION.md)) |
| `API_LOG_LEVEL`, `BACKEND_MEMORY` | API log level (`info`) and memory limit (`4g`) |

The database is on an internal network that only `migrate` and `backend` can
reach. The API uses the database owner role for both migrations and runtime.

To let anyone browse without the login page, set
`PEOPLE_GATOR_API__PUBLIC_LOGIN__USERNAME` and `__PASSWORD` in `API_ENV_FILE` to
an account from the users file. Give that account browse-only scopes; its
password is sent to every browser.

## Backups

Back up both volumes. The bundled database is PostgreSQL 16, so the
[backup worker](DATABASE_OPERATIONS.md#back-up-and-restore) can dump it.

## Production images without Compose

You can also run the images with your own tooling. From the repository root:

```sh
docker build -t people-gator-api:release people-gator-api
docker build --build-arg VITE_API_BASE_URL=/ -t people-gator-app:release people-gator-app
```

| Image | Details |
| --- | --- |
| API | Runs as UID/GID `10001:10001`; commands `api` (default), `migrate`, `seed`, `check` ([entry points](DATABASE_OPERATIONS.md#container-entry-points)); listens on port 8000 |
| Frontend | nginx on port 8080 with `/healthz`; the API address is fixed at build time by `VITE_API_BASE_URL` (`/` means same origin) |

With `VITE_API_BASE_URL=/`, your proxy must send `/api`, `/token/`,
`/.well-known/`, `/docs`, `/redoc` and `/openapi.json` to the API and all other
paths to the frontend. Serve the app over HTTPS only.

Run one migration job, check the result, then start the API:

```sh
docker run --rm --network production --env-file migration.env people-gator-api:release migrate
docker run --rm --network production --env-file runtime.env people-gator-api:release check
docker run -d --name people-gator-api --network production \
  --env-file runtime.env -v people-gator-storage:/data people-gator-api:release api
```

`production`, `migration.env` and `runtime.env` are yours to provide. Use a
migration role in `migration.env` and a restricted runtime role in
`runtime.env` ([database roles](DATABASE_OPERATIONS.md#database-roles)). The
storage volume must be writable by UID `10001`. Never seed a real database.
