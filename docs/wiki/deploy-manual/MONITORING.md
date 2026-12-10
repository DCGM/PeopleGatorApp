# Monitoring

This page is for operators who watch running environments: where logs, traces,
metrics and browser monitoring go, how to turn them on and how to check them.

## What is sent where

| Signal | Source | Destination | Turned on by |
| --- | --- | --- | --- |
| Container output | Every container (API, frontend nginx, migrate, seed) | Rotating `json-file` logs on the host | Always on |
| Application logs, traces and metrics | The API's OpenTelemetry SDK | Your OTLP HTTP collector (for example LGTM), which forwards to OpenObserve | `OTEL_ENDPOINT` |
| Browser sessions, errors and replays | The frontend's OpenObserve RUM SDK | OpenObserve, directly over HTTPS | `RUM_CLIENT_TOKEN` |

```mermaid
flowchart LR
  Browser -- RUM events --> OpenObserve
  Browser -- API requests with traceparent --> API
  API -- OTLP HTTP: logs, traces, metrics --> Collector[OTLP collector]
  Collector --> OpenObserve
  Containers[Container output] --> Local[json-file logs on the host]
```

The browser adds a `traceparent` header to its API calls, so a browser action
and the API trace it caused share one trace ID.

## Health

The API answers `GET /api/v1/health` with `status: ok` once startup, including
the database check, has succeeded. The frontend answers `/healthz`. Neither is
a full check of storage or outside services.

## Container logs

On a CI host, use the deploy utility ([Operations](OPERATIONS.md#check-status-and-logs-on-a-host)):

```sh
PYTHONPATH=deploy/people-gator-deploy/src python3 -m people_gator_deploy pr logs --pr 123 --tail 100
```

With Compose, for example locally:

```sh
docker compose -f compose.dev.yaml ps
docker compose -f compose.dev.yaml logs --tail 100 backend frontend db
```

The last failed service output of a deploy is in `last-error.log` in the
environment's state directory. Container logs stay on the host and are not
sent anywhere.

## Turn on logs, traces and metrics

1. Run an OTLP HTTP collector on a Docker network named `logging` on the host.
   Give it a traces, logs and metrics pipeline to your backend, such as
   OpenObserve.
2. Set `<PREFIX>_OTEL_ENDPOINT` to the collector's base URL, for example
   `http://lgtm:4318`. If it needs a login, set the secret `<PREFIX>_OTEL_HEADERS`
   to `Authorization=Basic …`.
3. Redeploy the environment.

The deployment then sets `PEOPLE_GATOR_API__OTEL__ENABLED=true` and the three
endpoints `/v1/traces`, `/v1/logs` and `/v1/metrics` for the API only. For a
self-hosted stack, set the same settings yourself ([API settings](CONFIGURATION.md#telemetry)).
Remove the variable and redeploy to turn it off.

Every record carries these labels:

| Attribute | Value |
| --- | --- |
| `service.name` | `people-gator-api` (the frontend is `people-gator-app`) |
| `deployment.environment.name` | `preview`, `staging` or `release` |
| `service.version` | Commit SHA for previews and staging, the tag for releases |
| `vcs.ref.head.revision` | The deployed commit |
| `people-gator.preview.pr` | Pull request number (empty outside previews) |
| `service.instance.id` | Host name of the container |

Filter by these in Grafana or OpenObserve. Records buffered in a container that
crashes, or sent while the collector is down, are lost. This is not an audit
archive.

## Turn on browser monitoring (RUM)

1. In OpenObserve, open **Ingestion → RUM** and copy the RUM client token. One
   token can serve all environments. It is visible to browsers by design; never
   use an account password or the collector's credentials here.
2. Set the secret `<PREFIX>_RUM_CLIENT_TOKEN`. Set `<PREFIX>_RUM_SITE` only if
   your OpenObserve host is not `openobserve.capturemyhand.com`.
3. Allow browser ingestion in OpenObserve from the preview, staging and
   production origins.
4. Redeploy the environment. Open tabs keep the old token until reloaded.

To turn RUM off, remove the `RUM_*` settings and redeploy.

| Deployment | `env` | `version` |
| --- | --- | --- |
| PR preview | `preview` | Commit SHA, plus `pr_number` |
| Staging | `staging` | Commit SHA |
| Release | `release` | Release tag |

## Check that it works

1. Open the app. In the browser's developer tools, check that
   `/api/v1/rum-config` shows the right environment and version, and that API
   requests carry a `traceparent` header.
2. In OpenObserve RUM, filter by service, environment and version and find your
   session.
3. In a preview, open the Documents list, then search **People** for
   **Ada Novak**. Open her profile and her linked page, then check the session
   replay. Text is masked.
4. Find the same `trace_id` in the API traces and check that the API span
   continues the browser span.
5. Check that the app still works when the collector or OpenObserve is down.

If application logs do not reach the collector, read the API container's own
output for exporter errors. A working app does not prove that logs are
delivered.

Never share unredacted response bodies, HAR files or collector headers.
