# API-key authentication

Protected routes accept either `Authorization: Bearer <JWT>` or `X-API-Key: <key>`.
Both headers return 400; missing or invalid credentials return 401; insufficient
endpoint scopes, and an API key whose user is inactive, return 403. Login and refresh continue to issue JWTs. Swagger's
Authorize dialog offers both methods; supply one at a time.

Set `PEOPLE_GATOR_API__API_KEYS__KEYS_PATH` to a JSON object in the configured
filesystem (default `peoplegator_api/api-keys.json`):

```json
{
  "archive-importer": {
    "display_name": "Archive importer",
    "username": "archive-service",
    "hash": "<Argon2 hash of the API key>",
    "scopes": ["people-gator:browse", "people-gator:ingest"]
  }
}
```

Generate a high-entropy secret and hash it with `argon2.PasswordHasher().hash`.
Store the secret in the integration client's secret store. Object keys are stable
identifiers; never reuse an identifier for a different identity. The username is
a service account under the configured JWT issuer, so matching JWT and API-key
users share the same database identity. Allowed scopes are browse, annotate,
ingest and admin, each prefixed with `people-gator:`. Entries accept only these
four fields.

The file is validated on every API-key request. Remove an entry to revoke a key
on its next use; `{}` revokes all keys. Missing, malformed or unreadable files are
configuration errors. Registration follows credential and scope verification;
a database unique constraint preserves the same ID under concurrent requests.
Display-name changes preserve that identity. Secrets and hashes are never stored
in the registry or returned by the API.

`GET /api/v1/api-keys` lists registered keys (`api_key_id`, `identifier`,
`display_name`, `user_id`), including revoked keys for historical filtering. It
requires browse access and supports cursor pagination and case-insensitive `q`
searches by name, identifier or ID. `GET /api/v1/user-filter-options` provides
`user_id` and `display_name` without granting access to user administration; `q`
searches names or IDs across all records. These lists feed the **Modified via
key**, **Created via key**, **Modified by** and **Created by** filters.

Run `uv run alembic upgrade head` before starting in schema validation mode. The
registry table comes from migration `d34a021b0001`, which extends the
complete-schema revision `c82e7f4a901d`. If the database was created in bootstrap
mode and already has these tables, follow the
[bootstrap adoption instructions](../developer-manual/DATABASE_MIGRATIONS.md#adopting-a-database-created-in-bootstrap-mode) first.

For the generated TypeScript client, select the method in the authentication
callback because each operation lists both available schemes:

```ts
const client = createClient({
  auth: (scheme) => scheme.name === 'X-API-Key' ? apiKey : undefined,
})
```

For JWT clients, return a token only when `scheme.scheme === 'bearer'`. Returning
a string for every scheme would send both headers and correctly receive 400.
The browser app keeps its existing JWT login flow.
