# Deploy Manual

For people who run PeopleGatorApp: on their own server, on a local computer, or
through the project's CI previews and releases.

## What gets deployed

PeopleGatorApp has four parts:

- the **frontend**, a Vue web app served by nginx;
- the **API**, a Python (FastAPI) service;
- **PostgreSQL** with the pgvector extension, which stores all records;
- **file storage** for page images, layouts, cached face crops and the users
  file: a Docker volume or an S3 bucket.

A reverse proxy (Traefik) sends `/api`, `/token/`, `/.well-known/`, `/docs`,
`/redoc` and `/openapi.json` to the API and everything else to the frontend.

## Ways to run it

| Way | Where | Read |
| --- | --- | --- |
| **Self-hosted** with Docker Compose | Your server, your domain | [Self-hosted deployment](SELF_HOSTED.md) |
| **Local** | Your computer, `http://localhost:8080` | [Local deployment](LOCAL_DEPLOYMENT.md) |
| **Pull request preview** | `https://pr-<N>.preview.peoplegator.dev`, one per open pull request | [Previews and releases](HOW_DEPLOYMENT_WORKS.md) |
| **Staging** | `https://staging.peoplegator.dev`, updated from `main` | [Previews and releases](HOW_DEPLOYMENT_WORKS.md) |
| **Production release** | `https://peoplegator.dev`, updated from `v*` tags | [Previews and releases](HOW_DEPLOYMENT_WORKS.md) |

Most installations need only the self-hosted setup. The previews, staging and
releases are the project's own CI/CD on dedicated servers:

```mermaid
flowchart LR
  PR[Pull request] -->|tests and images| Preview[PR preview]
  PR -->|merge| Main[main branch]
  Main -->|tests and images| Staging
  Main -->|push tag v*| Tag[Release tag]
  Tag -->|tests and images| Production
```

## All pages

| I want to | Read |
| --- | --- |
| Run PeopleGatorApp on my own server | [Self-hosted deployment](SELF_HOSTED.md) |
| Run the whole stack on my computer | [Local deployment](LOCAL_DEPLOYMENT.md) |
| Understand what CI does for pull requests, `main` and tags | [Previews and releases](HOW_DEPLOYMENT_WORKS.md) |
| Set up the CI servers, runners and GitHub for the first time | [First-time setup](FIRST_TIME_SETUP.md) |
| Look up a CI variable or secret, or manage logins | [GitHub variables and secrets](GITHUB_SETUP.md) |
| Release, redeploy, retry, check logs or remove previews | [Operations](OPERATIONS.md) |
| Look up an API setting (`PEOPLE_GATOR_API__*`) | [API settings](CONFIGURATION.md) |
| Migrate, back up, restore or repair the database | [Database operations](DATABASE_OPERATIONS.md) |
| Find logs, traces, metrics and browser monitoring | [Monitoring](MONITORING.md) |

Keep credentials in private files or GitHub Environment secrets, never in Git.
Check that you can restore a backup before you migrate real data.
