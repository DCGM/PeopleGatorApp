import type { LocationQuery, LocationQueryRaw, RouteLocationRaw } from 'vue-router'
import type { DocumentResponse, PageResponse } from '@/client'
import { fetchDocuments, fetchPages, type PageListParams } from '@/query/media'
import {
  GALLERY_ANNOTATED_KEY,
  GALLERY_NOT_VERIFIED_KEY,
  GALLERY_PERSON_KEY,
} from '@/viewmodels/gallery-person'
import { GALLERY_VIEW_KEY } from '@/viewmodels/gallery-view'

/** Forward only the context supported by document-page browsing, never scan filters. */
export function documentBrowseQuery(query: LocationQuery): LocationQueryRaw {
  const keys = [
    'selectedPerson',
    GALLERY_PERSON_KEY,
    GALLERY_NOT_VERIFIED_KEY,
    GALLERY_ANNOTATED_KEY,
    'gallery_sort',
    'gallery_dir',
  ]
  return {
    ...Object.fromEntries(
      keys.flatMap((key) => (typeof query[key] === 'string' ? [[key, query[key]]] : [])),
    ),
    [GALLERY_VIEW_KEY]: 'expanded',
  }
}

/** The page-strip filters an entry link carries, as page-list filters. */
export function stripPageFilters(query: LocationQuery): PageListParams {
  const person = query[GALLERY_PERSON_KEY] === 'on' ? single(query.selectedPerson) : undefined
  return {
    ...(person ? { 'filter.entity_id': [person] } : {}),
    ...(query[GALLERY_NOT_VERIFIED_KEY] === 'on'
      ? { 'filter.verification_state': ['not_verified' as const] }
      : {}),
    ...(query[GALLERY_ANNOTATED_KEY] === 'on' ? { 'filter.min_annotations_total_count': 1 } : {}),
  }
}

function single(value: LocationQuery[string] | undefined): string | undefined {
  return typeof value === 'string' && value.trim() ? value : undefined
}

/** Old Scans URLs are entry links only; cross-document scan search is retired. */
export function legacyScanLocation(query: LocationQuery): RouteLocationRaw {
  const document = single(query.document)
  const archive = single(query.archive_document)
  const library = single(query.library)
  const page = single(query.page)
  if (archive && library && !query.document)
    return {
      name: 'document-pages',
      params: { libraryId: library, documentId: archive },
      query: documentBrowseQuery(query),
    }
  if (document && !query.archive_document)
    return {
      name: 'document-source',
      params: { documentSourceId: document },
      query: { ...documentBrowseQuery(query), ...(library && { library }) },
    }
  if (page && !query.document && !query.archive_document) {
    const { pages_view: _expanded, ...context } = documentBrowseQuery(query)
    return { name: 'page-source', params: { pageSourceId: page }, query: context }
  }
  return { name: 'document-list', query: {}, hash: '' }
}

export type DocumentEntry = { sourceId: string } | { library: string; documentId: string }
export type DocumentEntryResult = {
  document?: DocumentResponse
  page?: PageResponse
}

/**
 * Resolve one document, including archive IDs in old library-scoped links, and
 * the first page kept by the strip filters the link carries.
 */
export async function resolveDocumentEntry(
  entry: DocumentEntry,
  legacyLibrary?: string,
  signal?: AbortSignal,
  pageFilters: PageListParams = {},
): Promise<DocumentEntryResult> {
  let document: DocumentResponse | undefined
  let library: string | undefined
  let archive: string | undefined
  if ('sourceId' in entry) {
    const result = await fetchDocuments({ 'filter.source_id': [entry.sourceId], limit: 1 }, signal)
    document = result.items.find((item) => item.source_id === entry.sourceId)
    if (document && legacyLibrary && document.library !== legacyLibrary) return {}
    if (document) {
      library = document.library
      archive = document.document_id
    } else if (legacyLibrary) {
      library = legacyLibrary
      archive = entry.sourceId
    }
  } else {
    library = entry.library
    archive = entry.documentId
  }
  if (!library || !archive) return {}
  if (!document) {
    const result = await fetchDocuments(
      {
        'filter.library': [library],
        'filter.document_id': [archive],
        limit: 1,
      },
      signal,
    )
    document = result.items.find((item) => item.library === library && item.document_id === archive)
  }
  const firstPage = async (filters: PageListParams) =>
    (
      await fetchPages(
        {
          'filter.library': [library],
          'filter.document_id': [archive],
          ...filters,
          sort: 'page_number',
          sort_direction: 'asc',
          limit: 1,
        },
        signal,
      )
    ).items.find((item) => item.library === library && item.document_id === archive)
  // Open the first page the strip filters keep; without one, the first page.
  const page =
    (Object.keys(pageFilters).length ? await firstPage(pageFilters) : undefined) ??
    (await firstPage({}))
  return { document, page }
}
