# Search and configurable filters

The application filters in four places: the **Documents** and **People** lists
(filter sidebar, or a drawer below 1024px), the **Person evidence** panel on a
person's Faces and Mentions tabs, and the page editor's own scan, page-strip and
right-panel settings. Page browsing goes through Documents and the page editor's
**Document pages** strip or its expanded grid.

The API exposes GET `/api/v1/search-people`, `/search-entities`, `/search-faces`,
`/search-pages` and `/search-documents`. Ordinary lists (`/people`, `/entities`,
`/faces`, `/text-mentions`, `/text-mention-groups`, `/documents`, `/pages`,
`/images`, `/sources`) use the same resource filter schemas without requiring a
search modality. Filter configuration is typed in `schemas/` and exposed by
`routes/v1/query_dependencies.py`; there is no separate runtime filter-definition
file or saved search-profile service.

## Queries, ranking and pagination

| Parameter | Meaning |
| --- | --- |
| `query.text` | Repeated unique nonblank text queries |
| `query.face_id` | Repeated unique existing reference-face UUIDs with usable cosine embeddings |
| `query.face_embedding_model` | Registered model stub; every reference needs a vector for it |
| `query.exclude_reference_face_id` | Exclude the reference faces; defaults to true |
| `query.score_aggregation` | `min` (default), `max` or `average` across query items within a modality |
| `query.score_fusion` | `rrf`, the supported rank-fusion mode |
| `limit`, `cursor`, `return_total_count` | Page size, opaque continuation token and optional full-match count |

At least one nonempty modality is required. Text relevance and cosine similarity
use higher-is-better semantics. Modalities rank independently after aggregation;
RRF sums `1 / (60 + rank)` using one-based ranks and equal modality weights.
Final order is score descending, then object UUID ascending. Raw text scores
are backend-specific; final scores are rank signals, not identity probabilities.
For `/search-people`, `/search-entities` and `/search-faces` only,
`query.entity_id=<UUID>` resolves reference inputs on the server. Repeat
`query.entity_annotations=faces`, `aliases`, or `name` to select any combination;
omission equals all three. Faces
use every linked, compatible finite nonzero vector for the selected model,
independently of frontend pagination and result filters. Aliases and name use the
recorded reference text. Alias selection does not restrict candidate matching to
candidate aliases. Explicit text/face inputs supplement selected entity inputs;
duplicated derived signals are counted once. `filter.entity_id` still restricts
results and never supplies reference inputs.

```text
/api/v1/search-faces?query.entity_id=<UUID>&query.entity_annotations=faces
/api/v1/search-entities?query.entity_id=<UUID>&query.entity_annotations=aliases&query.entity_annotations=name
```

Unknown entities and selections with no usable combined signal return **422
`invalid_search`**. Unsupported annotation values return 422 validation errors;
annotations without an entity are invalid. Individual derived faces with missing,
other-model or zero embeddings are skipped. Explicit face IDs remain strict:
missing IDs, missing model embeddings and zero/unusable cosine embeddings return
422 even alongside usable inputs. Undefined candidate cosine distances are
excluded before aggregation; a text match may still return that candidate with
`face_score=null`. Scores retain finite validation; internal result validation
failures are server errors, not malformed-query errors. No scores are fabricated.

With default reference exclusion, entity search excludes the reference entity;
face search excludes all of its linked faces, also for name/alias-only searches.
`query.exclude_reference_face_id=false` includes them. Face similarity uses
bounded HNSW retrieval (at most eight representatives, 200 candidates each).
Face text retrieval uses three separate trigram GIN predicates on
identifier, normalized entity name and normalized alias. Each branch applies
face/evidence filters before taking at most 200 candidates per term, with UUID
tie-breaking, then only those candidates enter similarity scoring
and aggregation. PostgreSQL's `pg_trgm.similarity_threshold` (default 0.3)
gates text candidates. The identifier index is added by migration
`d34a021b0012`. Cursors bind the original entity and canonical annotation selection;
changing either rejects reuse. Equivalent omitted/all or reordered selections
share the same fingerprint. Stored-input edits can change subsequent rankings.
Entity references require PostgreSQL; Weaviate returns 501 unsupported_operation
instead of silently ignoring them.

A person's Faces tab ends with two discovery sections that use these references.
**Found faces** (`/search-faces`) uses only stored face vectors and exposes
**Face model**, then **Assignment** and sorting. It has no modality selector or
text filter. `discovery_model` selects its model and
`discovery_assignment=assigned|unassigned` its assignment; `discovery_annotations`
and `discovery_text` do not affect face requests. **Similar people**
(`/search-entities`) has **Modalities**, **Face model** and a search field stored in
`people_annotations`, `people_model` and `people_text`; `discovery_annotations`
and `discovery_text` only seed that section when its own settings are absent.
Changing a section's settings restarts its pagination without changing the other
section or the evidence filters. Clear filters preserves the people search text.

Found faces initially occupies two rows with the same card dimensions as linked
faces. Its final **Show more** tile reveals two more rows, fetching another
14-record cursor page only when needed. Assignment is evaluated by the repository
before pagination: face lists/searches accept `filter.is_assigned=true` for
assigned records, `false` for unassigned records, or omission for both. Counts
cover the complete filtered search result set. Failed loads retain existing cards
and selection; Retry appears on the same tile. Assignment and merge failures
retain their selections and use the corresponding action for recovery. Similar
people shows the first 40 results.

Reference vectors are already stored; this search does not require an inference
service. Large reference sets use bounded representative/candidate retrieval as
documented in the [persistence guide](../../../people-gator-api/src/people_gator_api/persistence/README.md).

Without `sort`, ordinary lists sort UUID ascending. See [Sorting](#sorting).
Responses contain `items`, `limit`, `cursor` and nullable `total_count`. Reuse a
cursor only with the same inputs; changing a query, filter or sort restarts
pagination. Lists default to 50 items, searches to 20.
`limit=0` returns no items/cursor and can request a count.

## Sorting

Every browsable list accepts `sort` (a resource-allowlisted field, never a
column name) and `sort_direction` (`asc`/`desc`, requires `sort`). Unknown fields
or directions, `relevance` on an ordinary list and `sort_direction` alone return
422. A field without a direction uses its natural one: descending for
relevance, times and counts, otherwise ascending. The order applies to the
complete matching set **before** pagination and `total_count` is unaffected.

Semantics shared by every resource:

- Text compares lowercased, unaccented text in Unicode code-point order, then the
  exact recorded text, so `Ada`/`ADA`/`Áda` sort together but stay distinct.
- Counts compare numerically, times chronologically and IDs by UUID value.
- Assignment state orders `verified`, `manual`, `automatic`, then unassigned.
- Unknown values (no edit time, no source context, unassigned, no life date)
  sort last in **both** directions. Unknown document names compare as empty
  strings instead: first ascending, last descending, with source UUID ascending
  breaking ties. The displayed `Document <UUID>` fallback is not used for name
  sorting.
- The canonical UUID ascending is the final tie-breaker; an ID sort may be
  descending and is its own tie-breaker.
- PostgreSQL list cursors carry every key value and are bound to the query,
  filters, field and direction. Rows whose sortable value changes between pages
  can move across the boundary; no snapshot is promised.
- Searches sort their **complete ranked candidate set** before paging. Face
  similarity is bounded (200 HNSW neighbours per representative reference face,
  at most 8 representatives); people/document/page text retrieval keeps about
  200 candidates per term and signal. A non-relevance sort orders that whole
  set; it is not an exhaustive corpus-wide similarity scan.
- Weaviate keeps only the default orders. It accepts an explicit request for
  identity ascending (lists) or relevance descending (searches) and rejects
  other sorts (501). It also rejects exact text-mention `filter.name` (501).

| Collection (endpoint) | Fields | API default | UI default |
| --- | --- | --- | --- |
| People (`/people`, `/search-people`) | `relevance` (search), `name`, `surname`, `birth_date`, `death_date`, `last_touched_at`, `created_at`, `entity_id`, [assigned counts](#people-assigned-annotation-counts) | UUID / relevance | Name A–Z; Relevance while searching |
| Entities (`/entities`, `/search-entities`): Similar people, page-editor People | People fields except `surname`, `birth_date`, `death_date` | UUID / relevance | Similar people: Relevance; page editor: see [Page editor panels](#page-editor-panels) |
| Documents (`/documents`, `/search-documents`) | `relevance` (search), `name`, `library` (then archive ID), `document_id`, `page_count` (registered pages with the same library/archive ID), `verified_page_count`, `verified_page_percentage` (documents without pages last), `last_touched_at` (document processing), `created_at`, [count fields](#annotation-count-ordering-and-minima-78) | UUID / relevance | Name A–Z (unknown names first); Relevance while searching |
| Pages (`/pages`, `/search-pages`) | `relevance` (search), `library` (then document, page ID), `document_id` (then page ID), `page_id`, `page_number`, `last_touched_at`, `created_at`, count fields | UUID / relevance | Page strip: page number ascending, unknowns last |
| Faces (`/faces`, `/search-faces`) | `relevance` (similarity, search), `last_touched_at`, `link_state`, `confidence`, `source` (library, document, page), `person` (assigned person's name, then identity), `detection_id` | UUID / relevance | Profile Faces: Face ID; Found faces: Similarity. The page editor's Faces tab omits Similarity and Source |
| Text mentions (`/text-mentions`) | `text`, `last_touched_at`, `link_state`, `source`, `person`, `mention_id` | UUID | Text A–Z |
| Mention groups (`/text-mention-groups`) | `text`, `count`, `last_touched_at` (latest edit in the group) | Text A–Z | Text A–Z; groups and occurrences sort independently |

`person` orders each person's annotations contiguously, with unassigned ones
last; the page editor's **Group by person** views use it. Fixed-order exceptions:
filter option lists (users, API keys, libraries, documents) keep their predictable
label order; static navigation, statistics and batch-mutation responses are not
browsable result lists.

`GET /text-mention-groups` takes the mention filters and
`group_by=mention|document|page` (default `mention`). Mention groups return
`name`, `occurrence_count` and `last_touched_at` for every exact recorded text in
the complete filtered set, never normalizing spelling, case, accents or
punctuation. Document and page groups also return `source_id`, `source_kind`,
`library`, `document_id` and `page_id`, with the source's display label as
`name`. `filter.name` on `/text-mentions` selects one mention group's occurrences.

Each panel has one standard **Sort** select whose options are complete
strategies: every field in both directions, natural direction first (for
example *Name · A–Z*, *Name · Z–A*, *Last change · Newest first*).

Browser URLs keep one independent choice per panel, omitting defaults:

| Panel | URL keys |
| --- | --- |
| People, Documents | `sort`, `dir` |
| Profile faces; page-editor Faces tab | `face_sort`, `face_dir` |
| Profile mentions and occurrences; page-editor Mentions tab | `mention_sort`, `mention_dir` |
| Mention groups (profile and page editor) | `group_sort`, `group_dir` |
| Found faces / Similar people | `similar_sort`, `similar_dir` / `people_sort`, `people_dir` |
| Page strip | `gallery_sort`, `gallery_dir` |
| Page-editor People | `candidate_sort` (no direction) |
| Page-editor Latest changes | `activity_dir=asc` |

Sort values are part of each query key, so a new order starts at the first page.
Invalid or inapplicable values recover to the panel default with truthful
controls; an explicit choice that remains applicable survives switching between
browse and search. Filter tag removal and **Clear all filters** keep search and
sort. Related navigation to another resource carries no sort or cursor. Switching
pages inside the page editor (Previous/Next, the page strip, sidebar face and
mention links) keeps its scan filters, the right panel's tab and settings, and
the page strip's settings; the selected face, line and mention stay behind
(#193). Profile witnesses from an originating face search are pinned first and
labelled **Search hit**; the remaining faces follow the selected order.

## Filter reference

Prefix each field with `filter.` in HTTP requests. Different fields combine with
AND, repeated values within one field with OR. Omit inactive list fields instead
of sending empty lists. Unknown IDs do not mean unassigned annotations.

Every document, page, image, source, person/entity, face and text-mention
list/search uses the same shared criteria. The API applies modification fields to
the **returned record's own latest recorded change**, never to its owner,
creator/importer, verifier, an earlier editor or a linked annotation.

| Shared API field | Meaning |
| --- | --- |
| `library` | Actual source library; on entities, a linked annotation in that library |
| `document_source_id` | Internal registered document source UUID, including its direct annotations and registered pages in the same library/archive document |
| `page_source_id` | Internal registered page source UUID; source lists return only selected pages, never their parent documents. Other collections match records linked on those pages. Non-page UUIDs do not match |
| `entity_link_state` | OR of `automatic`, `manual`, `verified` assignment states; omit to include unassigned annotations |
| `last_touched_by_user_id` | Users responsible for the record's latest recorded change |
| `last_touched_by_api_key_id` | Registered API keys used for that latest change |
| `last_touched_from`, `last_touched_to` | Inclusive, timezone-aware modification bounds, normalized to UTC |
| `created_by_user_id`, `created_by_api_key_id`, `created_from`, `created_to` | The record's creation; see [Creation date and creator](#creation-date-and-creator) |

Library/document/page scope on sources does not require annotations: unannotated
sources remain browsable. Page scope does not expand to containing documents:
`/documents` returns no matches while a page selection is active. Library and
archive IDs are paired, so an archive UUID reused in another library cannot leak
results. On entities, scope and link state
must match one assigned face or mention. On documents, an explicit link criterion
must match an annotation within the selected document scope. Predicates
cannot combine unrelated links to manufacture a match. Faces and mentions apply
both scope and modification directly to themselves. Unknown history stays null
and cannot satisfy a modification criterion. Empty selections, invalid/timezone-less
bounds and reversed ranges return 422. Filtering and full counts precede pagination;
cursors include the criteria and must be discarded when they change.

| Resource | Additional applicable criteria |
| --- | --- |
| People (`/people`, `/search-people`) | The entity criteria below except `entity_type`, plus `birth_date_from`, `birth_date_to`, `death_date_from`, `death_date_to` ([life dates](#people-names-and-life-dates-123)) |
| Entities (`/entities`, `/search-entities`) | `entity_id`, `entity_type`, `wikidata_id`, `nlcr_authority_id`, related `source_id`, `detection_id`, `mention_id`, `has_mentions`, `has_detections`, [count ranges](#people-assigned-annotation-counts) |
| Faces | `entity_id`, exact `source_id`, `detection_id`, `is_assigned`; face-similarity search remains a separate modality |
| Text mentions and mention groups | `entity_id`, exact `source_id`, exact recorded `name` |
| Documents | `url`, archive `document_id`, exact internal `source_id`, linked `entity_id`, `detection_id`, `mention_id`, `has_unassigned_faces`, derived `verification_state`, count minima `min_<field>` and maxima `max_<field>`, `min_linked_entity_count`/`max_linked_entity_count` |
| Pages | `url`, archive `document_id`, archive `page_id`, exact `source_id`, linked `entity_id`, `detection_id`, `mention_id`, `has_mentions`, `has_faces`, `has_entities`, `verification_state`, count minima `min_<field>` |
| Images | `url`, exact `source_id`, linked `entity_id`, `detection_id`, `mention_id` |
| Sources (`/sources`) | `source_type`, `url`, exact `source_id`, linked `entity_id`, `detection_id`, `mention_id` |

`verification_state` takes `verified` and/or `not_verified` (#149). Pages match
their stored state. Documents match their derived state: verified when they have
registered pages and all are verified, so documents without pages are not
verified. The Documents sidebar's **Review** group offers **Verification**
(URL `verification=verified|not_verified`), and the page strip's **Not verified
only** toggle sets `gallery_not_verified=on`. The page editor keeps **Verify
page** and Previous/Next page available with the page list expanded; a verified
page shows a **Verified** menu with **Remove verification**. Previous and next
follow page-number order and preserve page-strip settings. The page strip shows a
verification progress ring before the document title and overlays a **Verified**
badge at the top of each verified thumbnail.

`has_unassigned_faces=false` includes documents without faces; text-mention
assignment never satisfies this face-specific condition. Documents reads it from
the URL key `unassigned=yes|no` and shows a removable tag; the sidebar has no
control for it. Link statistics describe the full record scope independently of
pagination and current filters. See
[modification metadata](ENTITY_PROCESSING_FILTERS.md).

With `$TOKEN` supplied securely, a text/assignment search looks like:

```sh
curl --fail --get http://127.0.0.1:8000/api/v1/search-people \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode 'query.text=Ada' \
  --data-urlencode 'filter.entity_link_state=manual' \
  --data-urlencode 'filter.entity_link_state=verified' \
  --data-urlencode 'return_total_count=true'
```

Use the token-in-memory [smoke example](API.md#example)
for a credential-safe first request. For document search, text can match document
names, exact URLs, libraries or archive document IDs, and evidence-linked entity
names/aliases; ordinary `/documents` lists do not accept `query.text`.

## View-local filters with shared controls (#52, #109)

Documents, People and the profile's **Person evidence** panel use
`SharedFilterControls`, `SharedFilterTags` and `shared-filters.ts`. Each screen
shows a subset of the controls; a shared value copied into the URL still applies
when its control is hidden. There are no separate evidence-library/document or
annotation actor/date facets.

| Screen | Filter groups and controls |
| --- | --- |
| Documents | **Source**: Libraries. **Review**: Verification. **Counts**: All annotations, Faces, Text mentions, People. **Created**: Created by, Created via key, Created from, Created to. **Modified**: Modified by, Modified via key, Modified from, Modified to |
| People | **Source**: Libraries, Documents, Pages. **Evidence**: link states, Assignment. **Counts**: All annotations, Faces, Text mentions. **Life dates**: Born from, Born to, Died from, Died to. **Created** and **Modified** as in Documents |
| Person evidence (profile Faces and Mentions tabs) | Every shared control |
| Page editor | None; see [Page editor panels](#page-editor-panels) |

| Browser URL | Shared API field |
| --- | --- |
| `library` | `filter.library` |
| `document` | `filter.document_source_id` (internal registered UUID) |
| `page` | `filter.page_source_id` (internal page UUID; never a pagination number) |
| `link_state` | `filter.entity_link_state` |
| `touched_by`, `api_key` | `filter.last_touched_by_user_id`, `filter.last_touched_by_api_key_id` |
| `touched_from`, `touched_to` | `filter.last_touched_from`, `filter.last_touched_to` |
| `created_by`, `created_key` | `filter.created_by_user_id`, `filter.created_by_api_key_id` |
| `created_from`, `created_to` | `filter.created_from`, `filter.created_to` |

People's **Assignment** (`assignment=faces|mentions`) sets `filter.has_detections`
or `filter.has_mentions`. Search text is `q` on Documents and People.

Times are UTC in URLs and browser-local in controls. Different fields AND;
multi-select values OR. Filters apply only in the current view. The top bar's
Documents and People sections, including the active one, open their default
listings; the logo and the **PeopleGator** breadcrumb open default Documents.
Related cards, profile tabs and page-strip navigation do not copy filters, search
text, sort or cursors. Returning through application links never restores old
filters. Explicit source links set only their named context: a Library cell or
the page editor's library breadcrumb opens Documents with `library=<name>`, and
the document breadcrumb opens that document's expanded page grid. Document name
and ID links open the document's first page. Record links retain their
person/page identity and explicit face/person selection.

In Documents, **Modified by U** filters documents; in People it filters entities;
on profile Faces/Mentions it filters each annotation's own change. A profile
identity remains visible even when none of its annotations match. Found faces and
Similar people search all accessible data and ignore the evidence filters' source,
modifier, date and link-state predicates. Their reference inputs, face model,
people search text and each result list's sort remain explicit discovery
choices; only changes to those effective criteria change the discovery cache key
and restart pagination. Invalid evidence filters do not block discovery.

Individual tag removal updates controls, URL and results immediately. Clear all
removes shared and the screen's specific filters while preserving search and sort.
Search clearing is separate. Copied links, reload and Back/Forward restore effective
state. New criteria restart pagination. Related navigation transfers no cursor,
sort or text modality: a person's name never becomes a literal face-image query.
Similarity witnesses (`origin_matched_face`, `origin_reference_face`)
identify real detections; they are not hidden filters. Witness faces are loaded
inside the current person and shared scope, independently of the first result page.

From 1024px, Documents and People show their filters in a left sidebar; below
that, **Show filters** opens them in a drawer. Applied filters are listed under
**Applied filters** after the selectors. The Person evidence panel follows the
panel rules in [AGENTS.md](../../../AGENTS.md): below 640px its filters start collapsed
behind a sliders button, tags remain visible and settings survive collapse.
Invalid copied UUIDs or bounds remain visible as removable tags and block list
requests until corrected or removed.

### Legacy URL and API compatibility

- `/scans` is an entry redirect: `document=<source UUID>` opens that document,
  `library` with `archive_document=<archive ID>` opens the archive document,
  `page=<UUID>` opens that page, and anything else opens Documents. Document
  entries open the expanded page grid. No Scans list remains.
- The router renames `evidence_library`, `evidence_document` and
  `evidence_source` to `library`, `document` and `page`. `evidence_user/key/from/to`
  become `touched_by`, `api_key`, `touched_from` and `touched_to` only on
  person and page-editor routes; elsewhere they are removed and the filter tags
  show "Removed unsupported filters from this link". Current date bounds take
  precedence over old ones. Obsolete `origin_person_*`, `origin_source_*`,
  `origin_discovery_*`, `origin_text` and `origin_return` keys are removed.
- HTTP `filter.evidence_*` parameters return 422 `unsupported_filter` naming the
  replacement, rather than silently broadening results or reinterpreting
  annotation edits. The schemas reject obsolete filter properties.

PostgreSQL implements the shared predicates. Weaviate rejects unsupported shared
scope/modification criteria instead of pretending to evaluate them.

## Page editor panels

The right panel has **People**, **Faces**, **Mentions** and **Info** tabs
(`panel=faces|mentions|info`; People is the default). `panel=activity`,
`panel=statistics` and `#link-statistics` open Info. Each tab keeps its own URL
settings while another is open:

| Tab | Settings (URL keys) |
| --- | --- |
| People | Search text `candidate_text`, attached face `candidate_face` and model `face_model`, attached mention texts `candidate_mention` (repeated), scope `people_scope=all|document|page`, order `candidate_sort=context|relevance|name|last_touched_at` |
| Faces | Scope `face_scope=document` (default this page), view `face_view=person` (default Flat), `face_sort`/`face_dir` |
| Mentions | Scope `mention_scope=document`, view `mention_view=person|flat` (default Group by text), `mention_sort`/`mention_dir`, `group_sort`/`group_dir` |
| Info | `activity_dir=asc` for **Latest changes** oldest first |

The People tab defaults to **This document** with order **Page, document,
others**: current-page people first, then the rest of the document (names A–Z
within each tier). Membership comes from either a linked face or text mention,
including direct document evidence; unrelated database people are excluded.
Entering search text, **Search people by this face** or attaching mention texts
switches to **All people** / **Similarity** across accessible data, ranked before
pagination; several texts are separate `query.text` terms combined with
`query.score_aggregation=max` (#205). Clearing the final input restores the
document scope and context order. Whitespace-only text is not a search. A copied
active-search URL defaults to all/similarity; explicit `people_scope` and
`candidate_sort` values still restore. Manual scope/order changes remain usable
while refining a search; starting a new face search resets to global similarity.
Ordinary face selection leaves the search attachment alone. The tab uses
`/entities` and `/search-entities` with `filter.entity_type=person`.

The scan toolbar's state toggles (Automatic, Manual, Verified, Unassigned) use
`page_link_state` and narrow faces only, on the scan and in the Faces tab;
pressed states combine as a union and none pressed shows every face. Link states
chosen together with Unassigned list linked faces first, then unassigned ones,
each in the chosen order. Mentions follow the transcription's own state toggles
(`highlight`), and `lines` controls which transcription lines show. These
settings do not change the page's identity membership or People search.
Switching pages inside the editor keeps them (#193); leaving the editor drops
them.

Info shows the page's face and mention statistics and **Latest changes**: the
page's faces and mentions merged by their own `last_touched_at`, loaded with
`sort=last_touched_at` in batches of 25 and grouped by local day. Unknown times
stay last. The page editor has no shared, creation or modification filters.

## Extending filters

Update the schema and HTTP dependency, repository predicates/counts/cursors,
export OpenAPI locally and regenerate the SDK, then update shared state, controls,
tags and query keys. Test actual AND/OR results, same-link restrictions, own-record
modification, unknown metadata and cursor reset. Extend the synthetic preview and
its preservation tests; follow [AGENTS.md](../../../AGENTS.md).

### Person mention display and selection

`mention_view` chooses Flat (default), Document, Page or Mention (`groups`); the
grouped views use `/text-mention-groups` with `group_by=document`, `page` or
`mention`. Mentions are expanded by default. `mention_density=compact` selects
the **Compact** option; removing it restores **Expand**. Changing density
preserves selection, while changing evidence filters, grouping or sorting clears
it.

Each group has a tri-state checkbox: unchecked selects its complete filtered
scope, mixed selects all, and checked clears it. Individual checkboxes update
the parent state. New cursor pages inherit a selected group's state. Group review
resolves all cursor pages before writing and excludes explicitly deselected
children; individual selections can be reviewed alongside complete groups.

Mention checkbox selection also supports additive Shift-click ranges in current
display order, forward or backward. Individual ranges include loaded occurrences
across expanded groups; compact group ranges include each group's full filtered
scope. Clear or a scope/sort change resets the anchor. Shift-clicking with no
anchor behaves like an ordinary checkbox click.

### Annotation count ordering and minima (#78)

Document and page browse and search accept the same fifteen numeric sort fields:
`{annotations|faces|mentions}_{total|automatic|manual|verified|unassigned}_count`.
For example, `sort=annotations_verified_count&sort_direction=desc` orders by
verified faces plus verified text mentions. All count sorts start descending;
`sort_direction=asc` reverses the numeric key. Canonical source UUID ascending
breaks ties in either direction. Changing a filter, field or direction requires
a new cursor; ordinary browse evaluates counts before keyset pagination.

Each field has an optional inclusive `filter.min_<field>` integer minimum, for
example `filter.min_faces_manual_count=2&filter.min_mentions_total_count=3`.
Minima combine with AND, including existing library, source, actor/date, content
and same-annotation evidence constraints. Zero imposes no restriction. Omission
also imposes no restriction; negative, fractional, null, boolean and malformed
values are rejected. Values must fit an exact JSON integer (0–9007199254740991).
GET parameter names and bounds are documented in the locally exported
OpenAPI/SDK.

A document counts its direct annotations plus annotations on registered pages
with the same library and archive document ID. A page counts only its own
annotations. All annotations is faces plus text mentions for each state; total
includes unassigned. States describe mutually exclusive annotation links, not a
resource review state. Counts are independent of evidence filters and loaded
previews; empty resources count as zero. Count sort/filter operations do not alter
First page selection, which remains in archive page-ID order.

Documents (`/documents`, `/search-documents`) also accept an inclusive
`filter.max_<field>` for every count field, plus `filter.min_linked_entity_count`
and `filter.max_linked_entity_count`. The linked count is the number of distinct
people linked by faces or text mentions anywhere in the document scope (the
table's Linked entities). Documents without such evidence count as zero, so a
maximum keeps them. A minimum greater than its maximum returns 422 (#111).

Search keeps its existing bounded candidate retrieval and ranking semantics.
Count minima constrain candidate retrieval; explicit count sorting orders the
supported candidate set before search pagination. It does not perform an
unbounded archive search.

The Documents sidebar's **Counts** group has **All annotations**, **Faces**,
**Text mentions** and **People** range controls: choose a state where offered
(All, Automatic, Manual, Verified, Unassigned), then Min and/or Max. URL keys are
`min_<field>`, `max_<field>`, `min_linked_entity_count` and
`max_linked_entity_count`, alongside `sort`/`dir`. Each applied bound has an
individually removable tag. Clear all preserves search and sort; clear search
preserves bounds. Reload and Back/Forward restore them. Invalid copied bounds
remain visible and block requests until corrected or removed. Showing a document
count column never changes the active query; clicking its header selects the
corresponding server sort. The page strip's Sort offers the count fields too.

## People: assigned annotation counts

Entity and person browse and search accept `filter.min_faces_total_count`,
`filter.max_faces_total_count`, `filter.min_mentions_total_count` and
`filter.max_mentions_total_count`. Bounds are independent, inclusive integers
from **0 through 9007199254740991**. Omission is unbounded, minimum zero imposes
no restriction, maximum zero selects zero, and equal bounds select an exact
count. Negative, fractional, boolean, malformed, oversized and inverted ranges
return validation errors. The four bounds combine with AND and retain existing
presence and same-evidence membership semantics.

Counts cover every face annotation and text-mention record currently assigned
to the entity, across automatic, manual and verified links. Generic image
occurrences and ownerless evidence contribute nothing. Repeated mention text
still represents separate annotations. Library, document, source, link-state and
actor/date filters select people according to their existing semantics; they do
not narrow these totals. For example, Mira Counts matches the faces document
but still has seven faces across documents and three mentions elsewhere.

`sort=faces_total_count`, `sort=mentions_total_count` and
`sort=annotations_total_count` order numerically, highest first by default;
`sort_direction=asc` selects lowest first. All annotations is exactly Faces plus
Text mentions. Zero is known and ties use canonical entity UUID ascending.
Ordinary API identity defaults and search relevance defaults remain unchanged.
Browse applies constraints and ordering before keyset pagination. Scored search
retains the shared bounded text/similarity candidate retrieval described above:
count constraints participate in retrieval and explicit sorts order the complete
supported candidate set before pagination, without promising unbounded retrieval.
Cursors are bound to filters and sort; incompatible cursors are rejected.

People's **Counts** controls use URL keys `min_<field>` and `max_<field>` (for
example `min_faces_total_count`) plus shared `sort`/`dir`.
Blank control values omit a bound. Tags remove individual bounds, so exact zero
appears as both ≥ 0 and ≤ 0. Clear all preserves search and sort; history and
reload restore bounds. Invalid URLs show an error and suspend fetching until
corrected. Assignment edits, review, unassignment, deletion and merge discard
People continuation pages and refresh totals and membership, retaining query
choices. Verification alone preserves assignment totals. Cards use the batched
entity statistics and show an em dash if a projection is unavailable.

Entity count filters and nondefault count sorts require PostgreSQL. The optional
Weaviate adapter rejects them explicitly rather than returning unfiltered results.

### People count states

People count ranges and sorts also support Verified, Manual and Automatic for
Faces, Text mentions and All annotations. For example,
`filter.min_faces_manual_count=3&filter.max_mentions_verified_count=1` combines
two person-wide ranges, while `sort=annotations_verified_count` sorts by the sum
of verified faces and mentions. `annotations_total_count` supports ranges too.
All twelve category/state fields accept independent inclusive minimum/maximum
bounds with the same strict integer and cursor rules as total counts.

Each category's range control selects All, Verified, Manual or Automatic. Several
states can be constrained together; tags identify and remove each bound. Result
cards show the state counts used by the active filters/sort from batched entity
statistics. Verification moves a link between state buckets without changing
totals; review and verification mutations restart People continuation pages.
Unassigned is intentionally absent: ownerless evidence cannot belong to a person.


## Creation date and creator

Creation criteria are shared by source/document/page/image, person/entity, face
and text-mention lists and applicable searches/grouped mentions. They always
describe the returned record's creation. A face's creator is independent of its
source's creator and its latest editor. Criteria combine with AND; repeated
creator IDs within one criterion combine with OR.

| API query parameter | Browser URL key | Control |
| --- | --- | --- |
| `filter.created_by_user_id` (repeatable UUID) | `created_by` | Created by |
| `filter.created_by_api_key_id` (repeatable UUID) | `created_key` | Created via key |
| `filter.created_from` (aware timestamp) | `created_from` | Created from |
| `filter.created_to` (aware timestamp) | `created_to` | Created to |

Date bounds are inclusive; one bound or equal bounds are valid. The API requires
an offset or UTC `Z` and rejects reversed intervals, invalid dates and empty
creator lists. Controls show local time and preserve UTC timestamps, including
microseconds, in copied URLs. Unknown creation fails an active creation criterion;
user-only registrations do not match a creation API-key filter. Modification
filters keep their separate meanings.

Documents and People show these controls in their **Created** group and the
Person evidence panel includes them, with the shared active tags, individual
removal, clear-all that preserves search, Back/Forward restoration and pagination
reset (#128). The page editor has no creation filters. The Weaviate adapter
rejects creation filters with an unsupported-operation response rather than
ignoring them. People, documents and pages also sort by `created_at`.


### Viewer bottom page strip (#131)

The **Document pages** strip gives noncurrent pages containing the person
selected in the right panel a single orange outer border, with no inner UI
border. The current page keeps its double orange border, including when it also
contains that person. The strip shows no per-page face or mention counters.

Select a person in the right panel, then enable **[Person name] only**
in the strip header to show pages with an assigned face **or** a linked text
mention for that person. The right panel owns the identity; the strip has no
person selector or active-filter tags. While enabled, the toggle follows changes
to the selected person. Turn it off to restore all pages. Without a selected
person it reads **Person only** and is disabled. **Not verified only** limits the
strip to pages that are not verified.

**With annotations** keeps pages with at least one face or text mention in any
state, unassigned included (`filter.min_annotations_total_count=1`,
URL `gallery_annotated=on`). It combines with the person and not-verified
filters. Document entry links that carry strip filters open the first page
those filters keep, or the first page when none match.

The header shows the page verification ring, the document name, the
current/total page position and face and mention verification progress, then
the filters and **Sort pages**; **Expand pages** sits at the end. From 58rem of
header width the filters are inline toggles; below that they collapse into one
**Filters** menu listing every option, with the active count on its button.
Each option has the same icon in both presentations. The name opens the
document, and the position the current page, in the digital library in a new
tab. The header wraps in narrow panes. The position uses the stored page number and complete registered-page
count, even while filtering.

The filter stays within the current library/document and runs before pagination
and counting. `selectedPerson` identifies the right-panel selection and
`gallery_person_only=on` enables the strip scope; both survive page-strip
navigation, previous/next, reload and history alongside `gallery_not_verified`,
`gallery_annotated`, `gallery_sort` and `gallery_dir`. A `gallery_person=<id>` link restores that person in the right
panel with the scope enabled. A filtered-out current page stays open; the strip
does not fetch every batch trying to find it.


### Expanded document pages (#140)

The bottom strip's **Expand pages** action switches the central viewer to a
row-first thumbnail grid with vertical scrolling; **Collapse pages** restores
the scan. Expansion is URL state (`pages_view=expanded`) and works through
canonical page URLs and page-source redirects. Selecting a thumbnail returns
to the viewer while preserving selected-person, person-only, not-verified and
page sort settings. Compact and expanded modes use the same document-scoped query,
face-or-mention predicate, page totals, orange highlights and automatic
pagination described above; expansion adds no new filters or counters.

## People: names and life dates (#123)

`Person` is a subtype of `Entity`, served like documents and pages over sources:
the typed routes `/api/v1/people`, `/people/{entity_id}`, `/people:batch`,
`/people/{target_entity_id}:merge(-batch)` and `/search-people` read and write
only people and expose optional `first_name`, `middle_names`, `surname`,
`birth_date`, `birth_date_precision`, `death_date` and `death_date_precision`.
`/entities` and `/search-entities` keep the shared entity fields, filters and
sorts; shared writes leave person fields unchanged.

Life dates have a precision on Wikidata's scale (#213): 9 year, 10 month, 11 day.
Requests write a date as `YYYY`, `YYYY-MM` or `YYYY-MM-DD` (from year 1); its
format sets the precision unless `*_precision` gives a coarser one, never a finer
one. Numbers, timestamps and date-times return 422, and a precision without its
date is invalid. A date is stored as the first day of its period with its
precision; responses render it at that precision (for example `1890` with
`birth_date_precision: 9`), and both fields are null together. Death before
birth returns 422 on create, patch, replace and merge, including against stored
values; a death known only to its year or month fails only when that whole period
precedes the birth.

`/people` and `/search-people` accept inclusive `filter.birth_date_from`,
`filter.birth_date_to`, `filter.death_date_from` and `filter.death_date_to` as
full `YYYY-MM-DD` dates. They compare the stored period start, so a birth known
only as `1890` matches a range that includes `1890-01-01`. A range never matches
an unknown date, combines with other filters using AND, and a reversed or invalid
range returns 422. `sort=surname` orders by surname, first name and then middle
names, comparing all three case- and accent-insensitively before their exact
text; `sort=birth_date` and `sort=death_date` compare the stored period starts
chronologically and default to ascending. Unknown values sort last in both
directions and the entity UUID breaks ties. `sort=name` keeps ordering by the
display name.

The profile's **Details** tab edits First name, Middle names, Surname, Born and
Died. Each date takes `YYYY`, `YYYY-MM` or `YYYY-MM-DD` (a bare year of up to
four digits is padded) with a **Year**/**Month**/**Day** precision select;
precisions finer than the typed date are disabled, and choosing a coarser one
shortens the date. Any other entry, such as a partly deleted date, shows an error
and sends nothing. People's **Life dates** group shows **Born from**, **Born to**,
**Died from** and **Died to** date-only pickers (URL `born_from`, `born_to`,
`died_from`, `died_to`, as `YYYY-MM-DD`, never converted to UTC times), with
removable tags, and Sort offers **Surname**, **Birth date** and **Death date**.
Weaviate stores the fields but rejects the date filters and these sorts.
