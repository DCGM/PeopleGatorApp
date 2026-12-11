<script setup lang="ts">
import {
  CircleDashed,
  ExternalLink,
  Highlighter,
  ImageOff,
  Maximize2,
  Minimize2,
  ScanFace,
  SlidersHorizontal,
  TextQuote,
  User,
} from '@lucide/vue'
import { useAutomaticPagination } from '@/composables/automatic-pagination'
import { computed, nextTick, ref, watch } from 'vue'
import type { RouteLocationRaw } from 'vue-router'

import LoadableImage from '@/components/custom/LoadableImage.vue'
import { Toggle } from '@/components/ui/toggle'
import PagePosition from './PagePosition.vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { ScrollArea } from '@/components/ui/scroll-area'
import type { PageGalleryItem } from '@/viewmodels/document-page-gallery'
import type { EntityLinkStats, PageSortField } from '@/client'
import SortControl from './SortControl.vue'
import VerificationBadge from './VerificationBadge.vue'
import VerificationProgress from './VerificationProgress.vue'
import type { SortOption, SortState } from '@/lib/sorting'
import { linkProgressBreakdown, pageProgressBreakdown } from '@/lib/verification'
import { sourceLinkClass, sourceLinkTextClass } from '@/lib/source-link'

const props = defineProps<{
  items: PageGalleryItem[]
  documentName?: string | null
  pageNumber?: number | null
  documentPageCount?: number | null
  verifiedPageCount?: number | null
  selectedPersonId?: string | null
  selectedPersonName?: string | null
  documentUrl?: string
  /** Digital-library address of the current page. */
  pageUrl?: string | null
  /** Document-wide face and mention link counts. */
  linkStats?: EntityLinkStats
  totalCount: number | null
  loading?: boolean
  error?: boolean
  highlightError?: boolean
  hasNextPage?: boolean
  isFetchingNextPage?: boolean
  location: (item: PageGalleryItem) => RouteLocationRaw
  sortOptions?: SortOption<PageSortField>[]
}>()
const expanded = defineModel<boolean>('expanded', { default: false })
const personOnly = defineModel<boolean>('personOnly', { default: false })
const notVerifiedOnly = defineModel<boolean>('notVerifiedOnly', { default: false })
/** Only pages with at least one face or text mention. */
const annotatedOnly = defineModel<boolean>('annotatedOnly', { default: false })
const sort = defineModel<SortState<PageSortField>>('sort')

const emit = defineEmits<{
  'load-more': []
  retry: []
  retryHighlights: []
}>()

const LINK_KINDS = [
  { key: 'faces', icon: ScanFace },
  { key: 'mentions', icon: TextQuote },
] as const

const list = ref<HTMLElement | null>(null)
const sentinel = ref<HTMLElement | null>(null)
const anyVerified = computed(() => props.items.some((item) => item.verified))

const personLabel = computed(() =>
  props.selectedPersonId ? `${props.selectedPersonName || 'Selected person'} only` : 'Person only',
)
const personHint = computed(() =>
  props.selectedPersonId ? personLabel.value : 'Select a person in the right panel to filter pages',
)
// One definition per filter, rendered as inline toggles or as menu items.
const filters = computed(() => [
  {
    key: 'person',
    label: personLabel.value,
    // The disabled state explains itself through the name and tooltip.
    name: personHint.value,
    hint: personHint.value,
    icon: User,
    class: 'min-w-0 max-w-36',
    disabled: !props.selectedPersonId,
    // Without a selected person the scope narrows nothing.
    active: personOnly.value && Boolean(props.selectedPersonId),
    set: (value: boolean) => (personOnly.value = value),
  },
  {
    key: 'not-verified',
    label: 'Not verified only',
    icon: CircleDashed,
    active: notVerifiedOnly.value,
    set: (value: boolean) => (notVerifiedOnly.value = value),
  },
  {
    key: 'annotated',
    label: 'With annotations',
    hint: 'Pages with a face or text mention',
    icon: Highlighter,
    active: annotatedOnly.value,
    set: (value: boolean) => (annotatedOnly.value = value),
  },
])
const activeFilterCount = computed(() => filters.value.filter((filter) => filter.active).length)

watch(
  [list, expanded],
  async () => {
    await nextTick()
    scrollCurrentIntoView()
  },
  { flush: 'post' },
)

function itemName(item: PageGalleryItem) {
  return `Page ${item.pageId}${item.current ? ', current page' : ''}${item.verified ? ', verified' : ''}${item.matchesSelectedPerson ? `, ${props.selectedPersonName || 'selected person'} appears on this page` : ''}`
}

/** Scroll only the strip, never the window, so the scan stays where it is. */
function scrollCurrentIntoView() {
  void nextTick(() => {
    const current = list.value?.querySelector<HTMLElement>('[aria-current="page"]')
    const viewport = list.value?.closest<HTMLElement>('[data-slot="scroll-area-viewport"]')
    if (!current || !viewport) return
    const target = current.getBoundingClientRect()
    const bounds = viewport.getBoundingClientRect()
    if (expanded.value) {
      if (target.top >= bounds.top && target.bottom <= bounds.bottom) return
      viewport.scrollTo?.({ top: viewport.scrollTop + target.top - bounds.top })
    } else {
      if (target.left >= bounds.left && target.right <= bounds.right) return
      viewport.scrollTo?.({
        left: viewport.scrollLeft + target.left - bounds.left - (bounds.width - target.width) / 2,
      })
    }
  })
}

/** A plain up/down wheel over the collapsed strip scrolls it sideways. */
function scrollStripWithWheel(event: WheelEvent) {
  if (expanded.value || event.ctrlKey || Math.abs(event.deltaX) >= Math.abs(event.deltaY)) return
  const viewport = list.value?.closest<HTMLElement>('[data-slot="scroll-area-viewport"]')
  if (!viewport) return
  const unit = [1, 16, viewport.clientWidth][event.deltaMode] ?? 1
  const delta = event.deltaY * unit
  const max = viewport.scrollWidth - viewport.clientWidth
  // At either end the wheel passes on, so the page can still scroll.
  if ((delta < 0 && viewport.scrollLeft <= 0) || (delta > 0 && viewport.scrollLeft >= max - 1))
    return
  event.preventDefault()
  viewport.scrollLeft += delta
}

watch(() => props.items.find((item) => item.current)?.pageId, scrollCurrentIntoView, {
  immediate: true,
})

// Recheck the visible end after every batch and when changing scroll direction.
useAutomaticPagination({
  target: sentinel,
  hasNextPage: () => Boolean(props.hasNextPage),
  isFetching: () => Boolean(props.loading || props.isFetchingNextPage),
  error: () => props.error,
  enabled: () => true,
  resetKey: expanded,
  loadMore: async () => {
    emit('load-more')
  },
})
</script>

<template>
  <nav
    class="document-page-gallery min-w-0 bg-background"
    :class="expanded && 'flex flex-col overflow-hidden'"
    :data-expanded="expanded || undefined"
    aria-label="Document pages"
    @keydown.stop
  >
    <div class="px-3 pt-2 sm:px-5" :class="expanded && 'flex min-h-0 flex-1 flex-col'">
      <div class="@container flex shrink-0 items-start gap-2">
        <div class="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-1 pb-1">
          <!-- One icon size for links, rings and glyphs, matched to the 12px text. -->
          <div class="flex min-h-7 min-w-0 flex-[1_1_12rem] items-center gap-2 [&_svg]:size-3.5">
            <VerificationProgress
              v-if="verifiedPageCount != null && documentPageCount != null"
              :verified="verifiedPageCount"
              :total="documentPageCount"
              hide-count
              :breakdown="pageProgressBreakdown(verifiedPageCount, documentPageCount)"
            />
            <h2
              id="document-pages-title"
              class="min-w-0 font-mono text-xs font-semibold text-secondary"
              :title="props.documentName || 'Document pages'"
            >
              <a
                v-if="documentUrl"
                :href="documentUrl"
                target="_blank"
                rel="noopener noreferrer"
                :class="sourceLinkClass"
                :aria-label="`${props.documentName || 'Document pages'}: open document in Digitální knihovna (new tab)`"
                data-slot="document-source-link"
                ><span :class="sourceLinkTextClass">{{
                  props.documentName || 'Document pages'
                }}</span
                ><ExternalLink class="shrink-0" aria-hidden="true"
              /></a>
              <span v-else class="block truncate">{{
                props.documentName || 'Document pages'
              }}</span>
            </h2>
            <PagePosition
              class="shrink-0"
              :number="pageNumber"
              :total="documentPageCount ?? (activeFilterCount ? undefined : totalCount)"
              :url="pageUrl"
            />
            <template v-if="linkStats">
              <VerificationProgress
                v-for="kind in LINK_KINDS"
                :key="kind.key"
                :verified="linkStats[kind.key]?.verified ?? 0"
                :total="linkStats[kind.key]?.total ?? 0"
                :noun="kind.key"
                :breakdown="linkProgressBreakdown(kind.key, linkStats[kind.key])"
                hide-count
                class="text-muted-foreground"
                :data-link-progress="kind.key"
                ><component :is="kind.icon" aria-hidden="true"
              /></VerificationProgress>
            </template>
          </div>
          <div class="flex min-w-0 max-w-full flex-wrap items-center gap-2">
            <!-- Wide header: filters inline. Narrow header: one menu holds them. -->
            <div class="hidden @[58rem]:contents" data-slot="page-filters-inline">
              <Toggle
                v-for="filter in filters"
                :key="filter.key"
                :model-value="filter.active"
                variant="outline"
                size="sm"
                :class="filter.class"
                :disabled="filter.disabled"
                :aria-label="filter.name"
                :title="filter.hint"
                @update:model-value="filter.set"
                ><component :is="filter.icon" aria-hidden="true" /><span class="truncate">{{
                  filter.label
                }}</span></Toggle
              >
            </div>
            <DropdownMenu>
              <DropdownMenuTrigger as-child>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  class="@[58rem]:hidden"
                  :aria-label="
                    activeFilterCount ? `Filters, ${activeFilterCount} active` : 'Filters'
                  "
                  data-slot="page-filters-menu"
                >
                  <SlidersHorizontal aria-hidden="true" />
                  Filters
                  <Badge v-if="activeFilterCount" variant="secondary">{{
                    activeFilterCount
                  }}</Badge>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" class="max-w-64">
                <DropdownMenuCheckboxItem
                  v-for="filter in filters"
                  :key="filter.key"
                  :model-value="filter.active"
                  :disabled="filter.disabled"
                  :aria-label="filter.name"
                  :title="filter.hint"
                  @update:model-value="filter.set"
                  @select.prevent
                  ><component :is="filter.icon" aria-hidden="true" /><span class="truncate">{{
                    filter.label
                  }}</span></DropdownMenuCheckboxItem
                >
              </DropdownMenuContent>
            </DropdownMenu>
            <div v-if="sort && sortOptions" class="min-w-0 max-w-full sm:max-w-44">
              <SortControl
                v-model="sort"
                :options="sortOptions"
                label="Sort pages"
                size="sm"
                compact-on-mobile
              />
            </div>
          </div>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          class="shrink-0"
          :aria-label="expanded ? 'Collapse pages' : 'Expand pages'"
          :aria-expanded="expanded"
          aria-controls="document-pages-list"
          :title="expanded ? 'Collapse pages' : 'Expand pages'"
          @click="expanded = !expanded"
          ><Minimize2 v-if="expanded" aria-hidden="true" /><Maximize2 v-else aria-hidden="true"
        /></Button>
      </div>
      <div v-if="props.error" class="flex flex-wrap items-center gap-2 py-3" role="alert">
        <p class="text-sm text-destructive">Could not load document pages.</p>
        <Button type="button" variant="outline" size="sm" @click="emit('retry')">
          Retry pages
        </Button>
      </div>
      <p
        v-else-if="
          !props.loading &&
          (documentPageCount === 1 ||
            (documentPageCount == null && !activeFilterCount && props.totalCount === 1))
        "
        class="sr-only"
        role="status"
      >
        This document has one registered page.
      </p>
      <div v-if="highlightError" class="flex items-center gap-2" role="alert">
        Could not check person matches.
        <Button variant="ghost" size="sm" @click="emit('retryHighlights')">Retry</Button>
      </div>
      <!-- Reka disables both scroll axes when either scrollbar unmounts. Give
           each orientation its own root so the old bar cannot disable the new one. -->
      <ScrollArea
        :key="expanded ? 'grid' : 'strip'"
        type="always"
        :orientation="expanded ? 'vertical' : 'horizontal'"
        class="w-full"
        :class="expanded && 'min-h-0 flex-1'"
        :viewport-props="{
          tabindex: 0,
          'aria-label': expanded ? 'Document pages grid' : 'Document pages strip',
        }"
        @wheel="scrollStripWithWheel"
      >
        <ol
          id="document-pages-list"
          ref="list"
          class="items-start gap-2 pb-4 pt-2"
          :class="
            expanded
              ? 'grid grid-cols-[repeat(auto-fill,minmax(min(100%,6rem),1fr))] w-full pl-1 pr-3'
              : 'flex min-h-32 sm:min-h-36 w-max min-w-full px-1'
          "
        >
          <li
            v-if="!props.loading && !props.error && props.totalCount === 0"
            role="status"
            :class="expanded && 'col-span-full'"
          >
            No matching pages.
          </li>
          <li
            v-for="item in props.items"
            :key="item.sourceId"
            :class="expanded ? 'min-w-0' : 'w-20 shrink-0'"
          >
            <RouterLink
              :to="props.location(item)"
              class="group flex flex-col items-center gap-1 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              :aria-label="itemName(item)"
              :aria-current="item.current ? 'page' : undefined"
              :title="`Page ${item.pageId}`"
              :data-current="item.current || undefined"
            >
              <!-- Badge sits above the page; the row is reserved so thumbnails stay aligned. -->
              <div v-if="anyVerified" class="flex h-5 w-full items-end">
                <VerificationBadge
                  v-if="item.verified"
                  state="verified"
                  class="max-w-full"
                  aria-hidden="true"
                />
              </div>
              <div
                data-page-thumbnail
                :data-person-match="item.matchesSelectedPerson || undefined"
                :aria-busy="item.matchesSelectedPerson === null && !highlightError"
                class="relative aspect-[8/11] w-full rounded-md"
                :class="
                  item.current
                    ? 'border-2 border-secondary ring-2 ring-secondary ring-offset-2'
                    : item.matchesSelectedPerson
                      ? 'border-0 p-0.5 ring-2 ring-secondary'
                      : 'border-2 border-border group-hover:border-accent'
                "
              >
                <LoadableImage
                  :src="item.thumbnailUrl"
                  :loading="item.thumbnailLoading"
                  alt=""
                  class="h-full w-full rounded-md bg-muted"
                  image-class="object-cover"
                >
                  <template #fallback>
                    <span
                      class="flex size-full flex-col items-center justify-center gap-1 text-muted-foreground"
                    >
                      <ImageOff class="size-4" aria-hidden="true" />
                      <span class="text-[0.625rem] leading-none">No preview</span>
                    </span>
                  </template>
                </LoadableImage>
              </div>
              <span
                class="w-full truncate text-center font-mono text-[0.6875rem] leading-tight"
                :class="item.current ? 'font-semibold text-foreground' : 'text-muted-foreground'"
              >
                {{ item.label }}
              </span>
            </RouterLink>
          </li>
          <li
            v-for="index in props.loading || props.isFetchingNextPage ? 3 : 0"
            :key="`loading-${index}`"
            class="aspect-[8/11] shrink-0 animate-pulse rounded-md border bg-muted"
            :class="expanded ? 'w-full' : 'w-20'"
            aria-hidden="true"
          />
          <li
            v-if="props.hasNextPage && !props.error"
            class="flex shrink-0 self-center"
            :class="expanded && 'col-span-full justify-center'"
          >
            <span ref="sentinel" class="block h-px w-px" aria-hidden="true" />
            <Button
              type="button"
              variant="outline"
              size="sm"
              :disabled="props.isFetchingNextPage"
              @click="emit('load-more')"
            >
              {{ props.isFetchingNextPage ? 'Loading pages…' : 'More pages' }}
            </Button>
          </li>
        </ol>
        <p v-if="props.loading" class="sr-only" role="status">Loading document pages…</p>
      </ScrollArea>
    </div>
  </nav>
</template>
