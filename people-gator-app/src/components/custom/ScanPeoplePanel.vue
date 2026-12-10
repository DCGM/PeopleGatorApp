<script setup lang="ts">
import { ScrollArea } from '@/components/ui/scroll-area'
import { computed, nextTick, ref, watch } from 'vue'
import { watchDebounced } from '@vueuse/core'
import { ChevronDown, Plus, ScanFace, Search, TextQuote, X } from '@lucide/vue'
import ListPagination from './ListPagination.vue'
import SearchFaceAttachment from './SearchFaceAttachment.vue'
import SearchTextAttachment from './SearchTextAttachment.vue'
import SimilarPersonItem from './SimilarPersonItem.vue'
import SimilarPersonItemSkeleton from './SimilarPersonItemSkeleton.vue'
import SortSelect from './SortSelect.vue'
import { SIDEBAR_TITLE } from './sidebar-title'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from '@/components/ui/input-group'
import { Button } from '@/components/ui/button'
import type { Face } from '@/viewmodels/document-workspace.types'
import type { SimilarPersonCandidate } from '@/viewmodels/similar-people.types'
import {
  PEOPLE_ORDERS,
  PEOPLE_SCOPES,
  type PeopleOrder,
  type PeopleScope,
} from '@/viewmodels/scan-sidebar'

const props = defineProps<{
  people: SimilarPersonCandidate[]
  scored: boolean
  loading: boolean
  totalCount?: number
  hasNextPage: boolean
  isFetching: boolean
  error?: unknown
  searchFaceId: string | null
  /** Mention texts attached as separate search terms (#205). */
  searchTexts?: readonly string[]
  /** Embedding models available for the attached face. */
  faceModels?: string[]
  faceModel?: string | null
  selectedFace: Face | null
  /** Name mentions selected on the scan, as assignment targets (#176). */
  selectedMentions?: ReadonlyArray<{ entityId: string | null; text?: string }>
  /** Whether the viewer may assign people to the selection. */
  canAssign?: boolean
  viewedPersonId: string | null
  assignmentPending?: boolean
  loadMore: () => Promise<unknown>
  retry: () => unknown
}>()
/** The applied name text; typing applies it after a pause, or at once on Search. */
const text = defineModel<string>('text', { required: true })
const scope = defineModel<PeopleScope>('scope', { required: true })
const order = defineModel<PeopleOrder>('order', { required: true })
const emit = defineEmits<{
  'update:faceModel': [model: string]
  removeFace: []
  /** Attach the face selected on the scan as the search reference. */
  attachSelectedFace: []
  /** Attach the texts of the mentions selected on the scan. */
  attachSelectedMentions: []
  removeText: [text: string]
  /** Remove the face and every mention text; typed text stays. */
  clearAttachments: []
  preview: [person: SimilarPersonCandidate]
  assign: [person: SimilarPersonCandidate]
  assignMentions: [person: SimilarPersonCandidate]
}>()

function faceAssignment(person: SimilarPersonCandidate) {
  const face = props.selectedFace
  if (!face) return 'none'
  if (face.personId === person.id) return 'assigned'
  return face.personId ? 'reassign' : 'assign'
}
const mentionCount = computed(() => props.selectedMentions?.length ?? 0)
function mentionsAssigned(person: SimilarPersonCandidate) {
  return (
    mentionCount.value > 0 &&
    (props.selectedMentions ?? []).every((mention) => mention.entityId === person.id)
  )
}

const draft = ref(text.value)
// Back/Forward, links and face Search replace the draft with the applied text.
watch([text, () => props.searchFaceId], () => (draft.value = text.value))
const changed = computed(() => draft.value.trim() !== text.value.trim())
// Typing searches after a short pause; Enter or Search apply it at once.
watchDebounced(draft, () => search(), { debounce: 300 })
function search() {
  if (changed.value) text.value = draft.value.trim()
}
/** Clearing applies at once; attachments stay. */
function clearText() {
  draft.value = ''
  search()
  group.value?.querySelector('input')?.focus()
}

const scopeLabel = computed(
  () => PEOPLE_SCOPES.find((item) => item.value === scope.value)?.label ?? '',
)
const faceModelValue = computed({
  get: () => props.faceModel ?? '',
  set: (value: string) => emit('update:faceModel', value),
})
const scopeValue = computed({
  get: () => scope.value,
  set: (value: string) => (scope.value = value as PeopleScope),
})
const orderOptions = computed(() =>
  PEOPLE_ORDERS.filter((option) => props.scored || !option.scored),
)
const orderValue = computed({
  get: () => order.value,
  set: (value: string) => (order.value = value as PeopleOrder),
})
// Search attaches one face and any number of mention texts.
const canAttachSelected = computed(
  () =>
    Boolean(props.selectedFace?.embeddingModel) && props.selectedFace?.id !== props.searchFaceId,
)
const canAttachMentions = computed(() =>
  (props.selectedMentions ?? []).some((mention) => {
    const value = mention.text?.trim()
    return Boolean(value) && !props.searchTexts?.includes(value!)
  }),
)
const attachmentCount = computed(
  () => (props.searchFaceId ? 1 : 0) + (props.searchTexts?.length ?? 0),
)
const countLabel = computed(() =>
  props.loading || props.totalCount === undefined
    ? ''
    : `${props.totalCount} ${props.totalCount === 1 ? 'result' : 'results'}`,
)
const group = ref<HTMLElement | null>(null)
const context = ref<HTMLElement | null>(null)
const results = ref<HTMLElement | null>(null)

// Removing a tag removes its focused button. Focus moves to the tag that takes
// its place, else the one before it, else to the add button.
let focusAfterRemoval: number | null = null
function removeAttachment(index: number, remove: () => void) {
  focusAfterRemoval = index
  remove()
}
watch(
  attachmentCount,
  (count, previous) => {
    const index = focusAfterRemoval
    focusAfterRemoval = null
    if (index === null || count >= previous) return
    const buttons = context.value?.querySelectorAll<HTMLElement>('[data-search-attachment] button')
    const next = buttons?.[Math.min(index, count - 1)]
    ;(
      next ?? context.value?.querySelector<HTMLElement>('[aria-label="Add search context"]')
    )?.focus()
  },
  { flush: 'post' },
)
const resetKey = computed(
  () =>
    `${scope.value}:${order.value}:${text.value}:${props.searchFaceId}:${JSON.stringify(props.searchTexts ?? [])}`,
)

// Bring a newly previewed candidate into view once it is loaded. Later batches
// leave the scroll position alone, so loading more never jumps back to it.
let revealPending = false
watch(
  () => props.viewedPersonId,
  (id) => (revealPending = Boolean(id)),
  { immediate: true },
)
watch(
  () => [props.viewedPersonId, props.people.length],
  async () => {
    if (!revealPending) return
    await nextTick()
    const viewed = results.value?.querySelector<HTMLElement>('[data-person-viewed="true"]')
    if (!viewed) return
    revealPending = false
    // Below 1024px the list grows with the page instead of scrolling inside its
    // panel; revealing there would scroll the page away from the selected scan
    // evidence and its card (#176).
    if (window.matchMedia?.('(max-width: 1023.98px)').matches) return
    viewed.scrollIntoView?.({ block: 'nearest' })
  },
  { flush: 'post', immediate: true },
)

defineExpose({ focus: () => group.value?.querySelector('input')?.focus() })
</script>

<template>
  <section class="flex min-h-0 flex-1 flex-col" aria-label="People">
    <form
      ref="group"
      class="flex shrink-0 flex-col gap-2 px-3 pt-3"
      role="search"
      aria-labelledby="people-search-title"
      @submit.prevent="search"
    >
      <h3 id="people-search-title" :class="SIDEBAR_TITLE">Search</h3>
      <InputGroup>
        <InputGroupInput v-model="draft" aria-label="Search people" placeholder="Name or alias" />
        <InputGroupAddon align="inline-end">
          <InputGroupButton
            v-if="draft"
            type="button"
            size="icon-xs"
            aria-label="Clear search"
            @click="clearText"
          >
            <X aria-hidden="true" />
          </InputGroupButton>
          <InputGroupButton type="submit" size="icon-xs" :disabled="!changed">
            <Search aria-hidden="true" />
            <span class="sr-only">Search</span>
          </InputGroupButton>
        </InputGroupAddon>
      </InputGroup>
      <!-- Always present with the add button, so the first attachment never shifts results. -->
      <div
        ref="context"
        class="flex min-h-8 min-w-0 flex-row flex-wrap items-center gap-2"
        role="group"
        aria-label="Search context"
      >
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <Button
              type="button"
              variant="outline"
              class="rounded-full"
              size="icon-xs"
              aria-label="Add search context"
            >
              <Plus aria-hidden="true" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent side="bottom" align="start" class="[--radius:0.95rem]">
            <DropdownMenuItem :disabled="!canAttachSelected" @select="emit('attachSelectedFace')">
              <ScanFace aria-hidden="true" />Selected face
            </DropdownMenuItem>
            <DropdownMenuItem
              :disabled="!canAttachMentions"
              @select="emit('attachSelectedMentions')"
            >
              <TextQuote aria-hidden="true" />Selected mentions
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <SearchFaceAttachment
          v-if="searchFaceId"
          :face-id="searchFaceId"
          @remove="removeAttachment(0, () => emit('removeFace'))"
        />
        <SearchTextAttachment
          v-for="(item, index) in searchTexts"
          :key="item"
          :text="item"
          @remove="removeAttachment(index + (searchFaceId ? 1 : 0), () => emit('removeText', item))"
        />
        <Button
          v-if="attachmentCount > 1"
          type="button"
          variant="ghost"
          size="xs"
          class="shrink-0"
          @click="removeAttachment(-1, () => emit('clearAttachments'))"
        >
          Remove all
        </Button>
      </div>
      <div class="flex min-w-0 flex-row flex-nowrap items-center gap-1" aria-label="Search options">
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <!-- A name or face search always covers all people. -->
            <Button
              type="button"
              variant="ghost"
              size="sm"
              :aria-label="`Scope: ${scopeLabel}`"
              :disabled="scored"
            >
              {{ scopeLabel }}<ChevronDown aria-hidden="true" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent side="bottom" align="start" class="[--radius:0.95rem]">
            <DropdownMenuRadioGroup v-model="scopeValue">
              <DropdownMenuRadioItem
                v-for="option in PEOPLE_SCOPES"
                :key="option.value"
                :value="option.value"
                >{{ option.label }}</DropdownMenuRadioItem
              >
            </DropdownMenuRadioGroup>
          </DropdownMenuContent>
        </DropdownMenu>
        <DropdownMenu v-if="searchFaceId && faceModels?.length">
          <DropdownMenuTrigger as-child>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              class="min-w-0 shrink"
              :aria-label="`Face model: ${faceModel ?? ''}`"
              :title="faceModel ?? undefined"
            >
              <span class="min-w-0 truncate">{{ faceModel }}</span
              ><ChevronDown aria-hidden="true" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent side="bottom" align="start" class="[--radius:0.95rem]">
            <DropdownMenuRadioGroup v-model="faceModelValue">
              <DropdownMenuRadioItem v-for="model in faceModels" :key="model" :value="model">{{
                model
              }}</DropdownMenuRadioItem>
            </DropdownMenuRadioGroup>
          </DropdownMenuContent>
        </DropdownMenu>
        <small class="ml-auto shrink-0 whitespace-nowrap text-muted-foreground" role="status">{{
          countLabel
        }}</small>
      </div>
    </form>
    <div class="flex shrink-0 flex-row flex-wrap items-center justify-between gap-2 px-3 pt-3">
      <h3 id="people-results-title" :class="SIDEBAR_TITLE">Results</h3>
      <SortSelect v-model="orderValue" :strategies="orderOptions" label="Sort people" size="sm" />
    </div>
    <ScrollArea
      role="region"
      class="min-h-0 flex-1"
      aria-labelledby="people-results-title"
      :aria-busy="loading || isFetching"
    >
      <div ref="results" class="px-3 pb-3 pt-2">
        <ul class="flex flex-col gap-2">
          <li v-for="person in people" :key="person.id">
            <SimilarPersonItem
              :person="person"
              :can-assign="Boolean(canAssign)"
              :face-assignment="faceAssignment(person)"
              :mention-count="mentionCount"
              :mentions-assigned="mentionsAssigned(person)"
              :assignment-pending="assignmentPending"
              :viewed="viewedPersonId === person.id"
              :data-person-viewed="viewedPersonId === person.id"
              @preview="emit('preview', $event)"
              @assign="emit('assign', $event)"
              @assign-mentions="emit('assignMentions', $event)"
            />
          </li>
        </ul>
        <SimilarPersonItemSkeleton v-if="loading" />
        <p
          v-else-if="!people.length && !hasNextPage && !error"
          class="py-6 text-center text-sm text-muted-foreground"
        >
          No matching people.
        </p>
        <ListPagination
          :has-next-page="hasNextPage"
          :is-fetching="isFetching"
          :error="error"
          error-text="Could not load people."
          :reset-key="resetKey"
          :load-more="loadMore"
          :retry="retry"
        />
      </div>
    </ScrollArea>
  </section>
</template>
