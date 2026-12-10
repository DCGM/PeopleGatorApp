# Local deployment

Run the whole PeopleGatorApp stack (proxy, database, API and frontend) on your
own computer with Docker Compose, for example to try a version or to demonstrate
it. To change the code, the [Developer Manual's local setup](../developer-manual/LOCAL_SETUP.md)
is faster.

## What you need

Docker with Compose 2.32 or newer. The stack expects a rootless Docker socket; on
rootful Docker set `DOCKER_SOCKET=/var/run/docker.sock`.

## Start it

1. Create a `.env` file in the repository root:

   ```dotenv
   POSTGRES_USER=people_gator
   POSTGRES_PASSWORD=people_gator
   POSTGRES_DB=people_gator
   ```

2. Start the stack:

   ```sh
   docker compose -f compose.dev.yaml up --build --watch
   ```

3. In a second terminal, load the synthetic sample data:

   ```sh
   docker compose -f compose.dev.yaml exec backend \
     uv run --locked python -m people_gator_api.cli.database migrate --adopt-bootstrap
   docker compose -f compose.dev.yaml exec backend \
     uv run --locked python -m people_gator_api.cli.seed
   ```

4. Open <http://localhost:8080> and sign in as `test` / `test`.

Code changes reload automatically (`--watch`). `HTTP_PORT`, `HTTP_HOST` and
`PUBLIC_ORIGIN` change the address.

## Stop or reset

```sh
docker compose -f compose.dev.yaml down       # stop, keep the data
docker compose -f compose.dev.yaml down -v    # stop and delete all data
```

## Try the production stack locally

You can also run [`compose.prod.yaml`](../../../compose.prod.yaml) on your
computer, as described in [Self-hosted deployment](SELF_HOSTED.md). It needs a
Traefik on the Docker network `web`; for plain HTTP set `TRAEFIK_TLS=false`,
`TRAEFIK_CERTRESOLVER=` and `APP_SCHEME=http`, with `APP_HOST=localhost`.
