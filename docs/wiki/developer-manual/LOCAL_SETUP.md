# Local setup

Run PeopleGatorApp on your computer with synthetic sample data. You need no real
archive data, cloud storage or AI services.

## What you need

- Git and Docker (with a running daemon)
- Node.js 24 (`^22.18.0 || >=24.12.0` works)
- [uv](https://docs.astral.sh/uv/); it installs Python 3.14 for you

Work in your own worktree as described in [`AGENTS.md`](../../../AGENTS.md#worktrees).

## Run it

**1. Install dependencies** (from the repository root):

```sh
(cd people-gator-api && uv sync --locked)
(cd people-gator-app && npm ci --no-audit --no-fund)
```

**2. Start a database** in Docker (port 55432, so it does not clash with a local PostgreSQL):

```sh
docker run -d --name people-gator-dev-db \
  -e POSTGRES_USER=test -e POSTGRES_PASSWORD=test -e POSTGRES_DB=people_gator \
  -p 127.0.0.1:55432:5432 -v people-gator-dev-postgres:/var/lib/postgresql/data \
  pgvector/pgvector:pg16
```

Next time, start it with `docker start people-gator-dev-db`.

**3. Configure the API.** Create `people-gator-api/.env`:

```dotenv
PEOPLE_GATOR_API__PERSISTENCE={"postgres":{"host":"127.0.0.1","port":55432,"user":"test","password":"test","database":"people_gator","schema_mode":"validate"},"weaviate":null}
PEOPLE_GATOR_API__STORAGE={"local":{"root":".cache/storage"},"s3":null}
PEOPLE_GATOR_API__HOST=127.0.0.1
PEOPLE_GATOR_API__PORT=8000
PEOPLE_GATOR_API__JWK__ISSUER=http://localhost:5173
PEOPLE_GATOR_API__JWK__AUDIENCE=localhost
```

**4. Create the schema, load sample data and start the API** (in `people-gator-api/`):

```sh
mkdir -p .cache/storage/peoplegator_api
cp example.users.json .cache/storage/peoplegator_api/users.json
uv run --locked python -m people_gator_api.cli.database migrate
uv run --locked python -m people_gator_api.cli.seed
uv run --locked people-gator-api
```

**5. Start the browser app** (in a second terminal, in `people-gator-app/`):

```sh
echo 'VITE_API_BASE_URL=http://localhost:8000' > .env.local
npm run dev -- --host 127.0.0.1 --port 5173
```

**6. Open** <http://localhost:5173> and sign in as `test` / `test`. Try searching
**People** for *Ada Novak*, or open the *Portrait album* document.

## Check that it works

```sh
curl http://127.0.0.1:8000/api/v1/health     # {"status":"ok"}
```

The API documentation is at <http://127.0.0.1:8000/docs>.

## Start again from scratch

The sample data remembers its progress in local storage, so reset both:

```sh
docker rm -f people-gator-dev-db && docker volume rm people-gator-dev-postgres
rm -rf people-gator-api/.cache/storage
```

Then repeat steps 2 and 4.

## Alternative: everything in Docker Compose

`docker compose -f compose.dev.yaml up --build --watch` starts Traefik,
PostgreSQL, the API and the app with live reload at <http://localhost:8080>. It
needs a root `.env` with `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB`.
Load sample data with:

```sh
docker compose -f compose.dev.yaml exec backend uv run --locked python -m people_gator_api.cli.database migrate --adopt-bootstrap
docker compose -f compose.dev.yaml exec backend uv run --locked python -m people_gator_api.cli.seed
```

Next: [Architecture](ARCHITECTURE.md).
