# API settings

This page is for operators who configure the API by hand, for example in a
self-hosted stack. It lists the `PEOPLE_GATOR_API__*` environment variables.

The CI deployments write these settings for you from
[GitHub variables and secrets](GITHUB_SETUP.md). The source of truth is
[`settings.py`](../../../people-gator-api/src/people_gator_api/settings.py).

## How settings are read

- Every name starts with `PEOPLE_GATOR_API__`. Nested groups use `__`, for
  example `PEOPLE_GATOR_API__PERSISTENCE__POSTGRES__HOST`.
- The API also reads a `.env` file in its working directory. Environment
  variables win.
- A whole group can be set as JSON, for example
  `PEOPLE_GATOR_API__STORAGE={"local":{"root":"/data"},"s3":null}`.
- Exactly one database and exactly one storage must be set.

## Server

| Setting | Default | Meaning |
| --- | --- | --- |
| `HOST`, `PORT` | `0.0.0.0`, `8000` | Listen address and port |
| `LOG_LEVEL` | `INFO` | Log level |
| `DEBUG`, `RELOAD` | `false` | Development only; the production image forces them off |

## Database

| Setting | Default | Meaning |
| --- | --- | --- |
| `PERSISTENCE__POSTGRES__HOST`, `__PORT`, `__USER`, `__PASSWORD`, `__DATABASE` | required | PostgreSQL connection |
| `PERSISTENCE__POSTGRES__SCHEMA_MODE` | `bootstrap` | `validate` for migrated databases; the production image always uses `validate` |
| `PERSISTENCE__POSTGRES__STARTUP_TIMEOUT_SECONDS` | `60` | How long startup waits for the database |
| `PERSISTENCE__POSTGRES__STARTUP_RETRY_INTERVAL_SECONDS` | `2` | Wait between connection attempts |

## Storage

| Setting | Default | Meaning |
| --- | --- | --- |
| `STORAGE__LOCAL__ROOT` | `./storage` | Local folder; must be writable by the API user |
| `STORAGE__S3__ACCESS_KEY_ID`, `__SECRET_ACCESS_KEY`, `__BUCKET_NAME`, `__REGION` | — | S3 storage, instead of local |
| `STORAGE__S3__ENDPOINT_URL` | none | For S3 providers other than AWS |
| `STORAGE__S3__TIMEOUT_SECONDS` | `30` | S3 request timeout |
| `PAGE_IMAGE`, `PAGE_IMAGE_CACHE`, `PAGE_LAYOUT`, `IMAGE_CONTENT`, `ALIGNED_FACE_CROP` | built in | Storage prefixes, image sizes and caching of media |
| `BATCH__MAX_*_BATCH_SIZE` | `10000` | Largest batch per request for entities, faces, text mentions and media |

## Login and access

| Setting | Default | Meaning |
| --- | --- | --- |
| `JWK__ISSUER` | `https://preview.peoplegator.dev` | Must be the app's origin, such as `https://people.example.org` |
| `JWK__AUDIENCE` | `preview.peoplegator.dev` | Must be the app's host name |
| `JWK__USERS_PATH` | `peoplegator_api/users.json` | Users file in storage |
| `JWK__KEY_PATH` | `peoplegator_api/jwks.json` | Login signing keys in storage; keep them between deploys |
| `JWK__ACCESS_TOKEN_LIFETIME_SECONDS` | `7200` | Token lifetime; also how long a removed user's token still works |
| `API_KEYS__KEYS_PATH` | `peoplegator_api/api-keys.json` | API keys in storage ([API keys](../api-manual/API_KEYS.md)) |
| `PUBLIC_LOGIN__USERNAME`, `PUBLIC_LOGIN__PASSWORD` | unset | Account the app opens as without the login page; sent to every browser ([Logins](GITHUB_SETUP.md#logins)) |
| `CORS__ALLOW_ORIGINS` | `[]` | JSON list of allowed browser origins |
| `CORS__ALLOW_ORIGIN_REGEX` | local addresses | Origin pattern; allows `localhost` by default |

A missing users file starts empty, with no built-in account. Sign-in sessions
live in memory and end when the API restarts.

## Telemetry

| Setting | Default | Meaning |
| --- | --- | --- |
| `OTEL__ENABLED` | `false` | Send logs, traces and metrics over OTLP HTTP |
| `OTEL__TRACES_ENDPOINT` | `http://lgtm:4318/v1/traces` | Full URL; `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` also works |
| `OTEL__LOGS_ENDPOINT` | `http://lgtm:4318/v1/logs` | Full URL; `OTEL_EXPORTER_OTLP_LOGS_ENDPOINT` also works |
| `OTEL__METRICS_ENDPOINT` | `http://lgtm:4318/v1/metrics` | Full URL; `OTEL_EXPORTER_OTLP_METRICS_ENDPOINT` also works |
| `DEPLOYMENT__ENVIRONMENT`, `__VERSION`, `__COMMIT`, `__PR_NUMBER` | set by each stack | Labels on telemetry: environment, version, commit and pull request number |

Set collector authorization with the standard `OTEL_EXPORTER_OTLP_HEADERS`.

## Browser monitoring (RUM)

| Setting | Default | Meaning |
| --- | --- | --- |
| `RUM__ENABLED` | `false` | Turn on OpenObserve browser monitoring |
| `RUM__CLIENT_TOKEN` | empty | RUM client token; required when enabled |
| `RUM__SITE` | `openobserve.capturemyhand.com` | OpenObserve host name |
| `RUM__ORGANIZATION_IDENTIFIER`, `RUM__APPLICATION_ID` | `default`, `people-gator-app` | OpenObserve organization and app name |
| `RUM__SESSION_SAMPLE_RATE`, `RUM__SESSION_REPLAY_SAMPLE_RATE` | `100` | Percent of sessions recorded and replayed |

See [Monitoring](MONITORING.md).

## Optional services

| Setting | Default | Meaning |
| --- | --- | --- |
| `EMBEDDING_SERVICE__*` | unset | Face detection and embedding service URLs and timeout |
| `OPENROUTER__API_KEY`, `__MODEL`, `__BASE_URL` | unset | Translation service; keep the key secret |

## Frontend

`VITE_API_BASE_URL` is set when the frontend image is built and is visible to
browsers. `/` means the API is on the same origin.
