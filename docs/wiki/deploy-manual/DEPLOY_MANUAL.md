# Deploy Manual

This manual is for operators who install, deploy and look after PeopleGatorApp.

## What gets deployed

PeopleGatorApp has four parts. The **frontend** is a Vue web app served by nginx.
The **API** is a Python (FastAPI) service. **PostgreSQL** with the pgvector
extension stores all records. **File storage** holds page images, media, user
accounts and login keys; it is an S3 bucket or a local Docker volume. Traefik
sends HTTPS requests for `/api`, `/token/`, `/.well-known/`, `/docs`, `/redoc`
and `/openapi.json` to the API and all other paths to the frontend.

## Environments

| Environment | Address | How it is updated |
| --- | --- | --- |
| Local development | `http://localhost:8080` (Compose Watch) | By the developer; see the [Developer Manual](../developer-manual/DEVELOPER_MANUAL.md) |
| PR preview | `https://pr-<N>.preview.peoplegator.dev` | CI, on every push to a pull request from this repository; removed when the pull request closes |
| Staging | `https://staging.peoplegator.dev` | CI, on every push to `main`; manual runs can reload its data |
| Production | `https://peoplegator.dev` | CI, when a `v*` tag on `main` is pushed |
| Self-hosted Compose | Your own host name | By hand, with `compose.prod.yaml` |
| Live preview | `https://live-preview.peoplegator.dev` | An older host that developers run with `compose.live-preview.yaml`; CI does not deploy it |

Previews use a synthetic demo database. Staging keeps its own database, which
can be loaded from a production backup. Production runs on real data.

## From pull request to production

```mermaid
flowchart LR
  PR[Pull request] -->|tests and images| Preview[PR preview]
  PR -->|merge| Main[main branch]
  Main -->|tests and images| Staging
  Main -->|push tag v*| Tag[Release tag]
  Tag -->|tests and images| Production
```

## Which page do I need?

| I want to | Read |
| --- | --- |
| Understand what CI does when I push | [How deployment works](HOW_DEPLOYMENT_WORKS.md) |
| Set up servers, runners and GitHub for the first time | [First-time setup](FIRST_TIME_SETUP.md) |
| Look up a GitHub variable or secret, or manage logins | [GitHub variables and secrets](GITHUB_SETUP.md) |
| Release, redeploy, retry, check logs or remove previews | [Operations](OPERATIONS.md) |
| Run PeopleGatorApp on my own server without CI | [Self-hosted production](SELF_HOSTED.md) |
| Look up an API setting (`PEOPLE_GATOR_API__*`) | [API settings](CONFIGURATION.md) |
| Migrate, back up, restore or repair the database | [Database operations](DATABASE_OPERATIONS.md) |
| Find logs, traces, metrics and browser monitoring | [Monitoring](MONITORING.md) |

Keep credentials in GitHub Environment secrets and private host files, never in
Git. Check that you can restore a backup before you migrate real data.
