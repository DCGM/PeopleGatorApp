# Deploy Manual

For operators who run PeopleGator for other people: PR previews, staging from
`main`, tagged production releases or a self-contained Docker Compose stack.

| Page | Read it for |
| --- | --- |
| [Deployment](DEPLOYMENT.md) | Choosing a deployment, images, start order, configuration and CI/CD |
| [Deployment entry points](DEPLOYMENT_ENTRY_POINTS.md) | Which file runs which environment |
| [Deployment setup](GITHUB_SETUP.md) | GitHub variables and secrets per environment, hosts, logins and conventions |
| [Host prerequisites](HOST_PREREQUISITES.md) | Docker, networks, shared PostgreSQL, runners and account isolation |
| [Deployment utility](DEPLOYMENT_UTILITY.md) | `people-gator-deploy` commands, lifecycle operations and recovery |
| [Production startup](PRODUCTION_STARTUP.md) | Container entry points: migrate, seed, check and API |
| [Database backups](DATABASE_BACKUPS.md) | Backup publisher, restore loader and scheduled worker |
| [Data maintenance](DATA_MAINTENANCE.md) | Reviewed audits, repairs and recovery on retained data |
| [Observability](OBSERVABILITY.md) | Logs, traces, metrics and dashboard queries |
| [OpenObserve RUM](OPENOBSERVE_RUM.md) | Browser monitoring and API trace forwarding |

Keep credentials in GitHub Environment secrets and host state directories, never
in Git. Verify a backup and its restore before migrating retained data.
