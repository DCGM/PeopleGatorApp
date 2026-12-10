# Entity processing filters

PostgreSQL person and entity lists and searches (`/people`, `/search-people`,
`/entities`, `/search-entities`) accept the same optional query parameters:

| Parameter | Value |
| --- | --- |
| `filter.last_touched_from` | Inclusive, timezone-aware lower bound |
| `filter.last_touched_to` | Inclusive, timezone-aware upper bound |
| `filter.document_source_id` | Repeated internal document source UUIDs |
| `filter.last_touched_by_user_id` | Repeated last-actor user UUIDs |
| `filter.last_touched_by_api_key_id` | Repeated registered API-key UUIDs |

Combine different fields with AND and repeated IDs within a field with OR.
Existing assignment filters and `query.text` compose with these fields. Invalid
or timezone-less timestamps and inverted ranges return 422. Times normalize to
UTC; historical unknown metadata remains null and is included without a matching
touch filter. Counts and cursors include all active filters.

A document matches assigned faces or text mentions on any page identified by the
same `(library, document_id)`. Pass the document's internal `source_id`, rather
than its archive `document_id`. Repeated occurrences do not duplicate identities.

Entity and person responses expose `last_touched_at`, `last_touched_by_user_id`
and nullable `last_touched_by_api_key_id`. `user_id` remains the original owner. Entity creation,
actual field/alias changes, evidence creation/reassignment/removal, source cascade
deletions and merges update touch in the same transaction. Reassignment touches
both identities; merge touches the result. Reads, identical assignments, empty
patches and alias reordering preserve touch. JWT changes clear prior API-key
attribution. Batch and automated HTTP requests use the same repository paths.

Direct repository callers must provide their `GenericActor` (or `AuthContext`)
for mutations; merge and evidence/source delete methods require `context=`.
The transactional implementation and migrations target PostgreSQL. The legacy
Weaviate adapter already lacks atomic merge support and is not a transactional
alternative for this feature.

The People list's **Modified** group (Modified by, Modified via key, Modified
from, Modified to) stores these filters in repeated `touched_by` and `api_key` and
single `touched_from` and `touched_to` URL parameters; its **Source** group stores
repeated `library`, `document` and `page`. URL timestamps are UTC; the
controls use the browser's local timezone. Filter changes select a new query
cache entry and start from its first page. Individual tags and **Clear all
filters** remove filters while preserving the search text.

A person's **Statistics** tab ends with **Last change**: "modified just now",
minutes or hours ago within a day, otherwise "modified on" the browser-local date.
Hovering it shows the exact local time. **Modified by** shows the last user's
display name and **API key** the key's name or "No API key"; both expose their IDs
on hover and fall back to IDs when lookup data is unavailable. Records without
recorded history show "Not recorded". Saving a changed profile field updates the
information.

To regenerate the TypeScript client from a local schema, use the application's
normal environment/settings and run from `people-gator-api`:

```sh
uv run python scripts/export_openapi.py /tmp/people-gator-openapi.json
```

Then run from `people-gator-app`:

```sh
npm run openapi-ts -- --input /tmp/people-gator-openapi.json
```

## Unified source and latest-modification criteria (#52)

Documents, pages, entities, faces and mentions share `library`,
`document_source_id`, `page_source_id`, `entity_link_state` and `last_touched_*`.
The latest-modification criteria always describe the records returned by that
collection. Selecting user U in People filters the entity's own latest modifier;
it does not mean an entity with a face/mention edited by U. Selections are local
to each view; application navigation does not transfer them (#109). Faces and
mentions apply these same fields to their own metadata. Creation (#128),
ownership, verification and historical edits remain independent.

Scope follows real source relationships. A registered document includes its
pages in the same library/archive document; a page scope returns that page from
`/pages`, no documents from `/documents`, and linked annotations/entities on that
page elsewhere. Source-only browsing includes unannotated documents/pages.
Repeated values OR and different fields AND. Linked criteria must match the same
annotation. Counts and filters precede pagination. Unknown history never matches
a time or actor criterion. No migration invents historical attribution.

`filter.evidence_*` HTTP parameters fail with 422 `unsupported_filter` and a
replacement name. They must not silently change meaning. The browser renames
same-meaning `evidence_*` URL keys, removes obsolete origin context and shows a
notice when it drops annotation-edit criteria on a resource list. See the complete
[filter reference and URL compatibility policy](../../docs/SEARCH_FILTERS.md).

Material annotation changes, including merges, unassignments and embedding edits,
update annotation time/actor. Identical writes and reads do not. JWT changes clear
previous API-key attribution; creation/import attribution remains unchanged.
