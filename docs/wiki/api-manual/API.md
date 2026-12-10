# API overview

The PeopleGatorApp API is a JSON HTTP API under `/api/v1`. The browser app and
ingestion clients, such as the [PeopleGator](https://github.com/LIBCAS/PeopleGator)
processing tool, use the same endpoints. The running service publishes its exact
contract: interactive documentation at `/docs` and `/redoc`, and the OpenAPI
schema at `/openapi.json`.

## Authentication

Every endpoint except `/api/v1/health`, `/api/v1/app-config`,
`/api/v1/rum-config` and the key discovery routes needs one credential:

| Credential | How to use it |
| --- | --- |
| Bearer token | `POST /token/login` with a form body (`username`, `password`, optional `scope`) returns an access and a refresh token. Send `Authorization: Bearer <access token>`; renew with `POST /token/refresh`. Signing keys are at `/.well-known/jwks.json`. |
| API key | Send `X-API-Key: <key>` with a key registered for a user. See [API keys](API_KEYS.md). |

Sending both returns 400, a missing or invalid credential 401 and a missing scope 403.

| Scope | Allows |
| --- | --- |
| `people-gator:browse` | Lists, searches, media reads, filter options and translation |
| `people-gator:annotate` | Creating and editing identities, linking, unlinking and verifying faces and mentions, editing mention text, numbering and verifying pages |
| `people-gator:ingest` | Registering and reading sources, creating faces and mentions, uploading page images and layouts |
| `people-gator:admin` | Deleting identities, evidence and sources, merging identities, managing users, and registering and unregistering face models |

Scopes are explicit: `admin` does not include the others. Every change records
the acting user and, for key requests, the key. More detail:
[Architecture → Access rules](../developer-manual/ARCHITECTURE.md#access-rules).

## Resources

| Area | Endpoints |
| --- | --- |
| People and other identities | `/people`, `/entities` (create, read, `PATCH`, `PUT` create-or-replace, delete, `:batch`, `:merge`, `:merge-batch`) |
| Sources | `/documents`, `/pages`, `/images` (register, `lookup` by archive identity, read, delete, `:batch`) and the generic `/sources` |
| Page media | `/pages/{id}/image`, `/pages/{id}/page-layout` (`GET`, `PUT`), `/pages/{id}/text-mentions-spans`, `/images/{id}/content` |
| Evidence | `/faces` and `/text-mentions` (create, read, `PATCH`, delete, `:batch`); `/text-mention-groups`; `/faces/{id}/aligned_crop` ([aligned face crops](ALIGNED_FACE_CROPS.md)) |
| Search | `/search-people`, `/search-entities`, `/search-faces`, `/search-pages`, `/search-documents` |
| Face models | `/face-models` (list, register), `/face-models/{model_stub}` (`DELETE` an unused model) |
| Users and keys | `/me`, `/users`, `/api-keys`, `/user-filter-options`, `/document-library-filter-options` |
| Other | `/translate`, `/health` |

Identity endpoints accept and return person fields such as structured names,
life dates with their precision and the portrait
([person portraits](PERSON_THUMBNAILS.md)); `/entities` keeps the generic shape.

## Lists, search and pagination

Lists and searches share these query parameters:

| Parameter | Meaning |
| --- | --- |
| `limit` | Items per response, default 50; `0` returns only the total |
| `cursor` | Opaque cursor from the previous response; valid only with the same query |
| `return_total_count` | Also count every match, independent of `cursor` and `limit` |
| `sort`, `sort_direction` | Sort key and `asc` or `desc` |
| `filter.*` | Filters, for example `filter.library`, `filter.entity_link_state`, `filter.birth_date_from` |
| `query.*` | Search inputs, for example `query.text`, `query.face_id`, `query.entity_id` |

Responses have the shape `{"items": [...], "limit": 50, "total_count": null,
"cursor": "..."}`; request the next page with the returned `cursor` until it is
null. Every filter, sort and ranking rule is described in
[Search filters](SEARCH_FILTERS.md) and [Entity processing filters](ENTITY_PROCESSING_FILTERS.md).

## Batches and errors

`:batch` endpoints take a JSON array of up to 10,000 items and return results in
input order. They are not guaranteed to be atomic across all storage backends,
so check the results and make retries idempotent.

Application errors return `{"code": "...", "message": "..."}` with a 4xx status,
for example `unsupported_filter` or `not_found`. Request validation errors return
422 with FastAPI's `detail` list.

## Importing data

Import in dependency order: register face models, register document, page or
image sources (keep the returned source IDs), create identities, then faces and
text mentions, then upload page images and layouts. The full order and rules are
in [Database → Ingestion order](../developer-manual/DATABASE.md#ingestion-order).

## Example

```sh
API=http://localhost:8000
TOKEN=$(curl -s -X POST "$API/token/login" -d username=test -d password=test \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -s -H "Authorization: Bearer $TOKEN" \
  "$API/api/v1/search-people?query.text=Ada%20Novak&limit=5"
```

Searches use the face model `gaunernst/vit_small_patch8_gap_112.cosface_ms1mv3`
unless `query.face_embedding_model` names another registered model.

An administrator can unregister a face model that has no stored vectors. The
stub may contain `/`; send it unencoded. Deletion returns 204 and also drops the
model's search index, 404 `not_found` for an unknown stub, 409
`face_model_in_use` while any face still has a vector for the model, and 501
`unsupported_operation` on the Weaviate backend. Vectors are never deleted with
the model.

```sh
curl -s -X DELETE -H "Authorization: Bearer $ADMIN_TOKEN" \
  "$API/api/v1/face-models/vit_small_patch8_gap_112.cosface_ms1mv3"
```

The browser app uses a TypeScript client generated from this schema; see
[Development → Updating the API client](../developer-manual/ADDING_A_FEATURE.md#6-regenerate-the-browser-apps-api-client).
