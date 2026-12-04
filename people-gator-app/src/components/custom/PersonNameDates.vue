<script setup lang="ts">
import { computed, reactive, ref, useId, watch } from 'vue'

import { useCanAnnotate } from '@/composables/can-annotate'
import EditableActions from '@/components/custom/EditableActions.vue'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  formatLifeDate,
  LIFE_DATE_FORMAT_ERROR,
  LIFE_DATE_PRECISIONS,
  lifeDatePrecision,
  lifeDatesError,
  normalizeLifeDateInput,
  truncateLifeDate,
  type LifeDatePrecision,
} from '@/lib/life-dates'
import type { PersonNameDates } from '@/viewmodels/person-detail.types'

const props = defineProps<{ modelValue: PersonNameDates }>()
const emit = defineEmits<{ 'update:modelValue': [value: PersonNameDates] }>()

const FIELDS = [
  { key: 'firstName', label: 'First name', type: 'text' },
  { key: 'middleNames', label: 'Middle names', type: 'text' },
  { key: 'surname', label: 'Surname', type: 'text' },
  { key: 'birthDate', label: 'Born', type: 'date' },
  { key: 'deathDate', label: 'Died', type: 'date' },
  // Date fields are text inputs: YYYY, YYYY-MM or YYYY-MM-DD (see normalizeLifeDateInput).
] as const
type DateKey = 'birthDate' | 'deathDate'

const canEdit = useCanAnnotate()
const editing = ref(false)
const submitted = ref(false)
const draft = reactive<PersonNameDates>({ ...props.modelValue })
const errorId = useId()
// A precision chosen below the typed date's (#213); typing a date follows its format again.
const lowered = reactive<Record<DateKey, LifeDatePrecision | undefined>>({
  birthDate: undefined,
  deathDate: undefined,
})
// Dates are typed as text so a partly cleared date is visible, not silently empty.
function typedPrecision(key: DateKey): LifeDatePrecision | undefined {
  const value = normalizeLifeDateInput(draft[key])
  return value ? lifeDatePrecision(value) : undefined
}
function precisionOf(key: DateKey): LifeDatePrecision | undefined {
  const typed = typedPrecision(key)
  return typed && (Math.min(lowered[key] ?? typed, typed) as LifeDatePrecision)
}
function dateOf(key: DateKey): string | undefined {
  const value = normalizeLifeDateInput(draft[key])
  const precision = precisionOf(key)
  return value && precision ? truncateLifeDate(value, precision) : value
}
const normalizedDates = computed(() => ({
  birthDate: dateOf('birthDate'),
  deathDate: dateOf('deathDate'),
}))
const error = computed(() => {
  if (!submitted.value) return undefined
  const { birthDate, deathDate } = normalizedDates.value
  if (birthDate === undefined || deathDate === undefined) return LIFE_DATE_FORMAT_ERROR
  return lifeDatesError(birthDate, deathDate)
})

function typeDate(key: DateKey, value: string | number) {
  draft[key] = String(value)
  lowered[key] = undefined
}
function choosePrecision(key: DateKey, value: unknown) {
  lowered[key] = Number(value) as LifeDatePrecision
}

watch(
  () => props.modelValue,
  (value) => {
    if (!editing.value) Object.assign(draft, value)
  },
  { deep: true },
)

function display(key: keyof PersonNameDates) {
  const value = props.modelValue[key]
  return value && key.endsWith('Date') ? formatLifeDate(value) : value
}

function begin() {
  Object.assign(draft, props.modelValue)
  Object.assign(lowered, { birthDate: undefined, deathDate: undefined })
  submitted.value = false
  editing.value = true
}

function save() {
  submitted.value = true
  // An incomplete or invalid date keeps the editor open and sends nothing.
  if (error.value) return
  const next: PersonNameDates = {
    firstName: draft.firstName.trim(),
    middleNames: draft.middleNames.split(/\s+/).filter(Boolean).join(' '),
    surname: draft.surname.trim(),
    birthDate: normalizedDates.value.birthDate!,
    deathDate: normalizedDates.value.deathDate!,
  }
  Object.assign(draft, next)
  editing.value = false
  emit('update:modelValue', next)
}

function cancel() {
  Object.assign(draft, props.modelValue)
  editing.value = false
}
</script>

<template>
  <section aria-label="Name and life dates" class="mt-4 flex min-w-0 items-start gap-2">
    <div class="min-w-0 flex-1 text-sm">
      <dl class="flex min-w-0 flex-wrap gap-x-5 gap-y-2">
        <div
          v-for="field in FIELDS"
          :key="field.key"
          class="flex min-w-0 max-w-full items-center gap-2"
        >
          <dt class="shrink-0 text-xs font-semibold uppercase text-muted-foreground">
            {{ field.label }}
          </dt>
          <dd class="flex min-w-0 max-w-full flex-wrap items-center gap-2">
            <template v-if="editing && field.type === 'date'">
              <Input
                :model-value="draft[field.key]"
                type="text"
                placeholder="YYYY-MM-DD"
                :aria-label="field.label"
                :aria-invalid="!!error"
                :aria-describedby="error ? errorId : undefined"
                class="h-8 w-32 max-w-full"
                @update:model-value="typeDate(field.key, $event)"
                @keydown.enter.prevent="save"
                @keydown.esc.prevent="cancel"
              />
              <Select
                :model-value="precisionOf(field.key) ?? 11"
                :disabled="!typedPrecision(field.key)"
                @update:model-value="choosePrecision(field.key, $event)"
              >
                <SelectTrigger
                  :aria-label="`${field.label} precision`"
                  size="sm"
                  class="max-w-full"
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem
                    v-for="precision in LIFE_DATE_PRECISIONS"
                    :key="precision.value"
                    :value="precision.value"
                    :disabled="precision.value > (typedPrecision(field.key) ?? 11)"
                  >
                    {{ precision.label }}
                  </SelectItem>
                </SelectContent>
              </Select>
            </template>
            <Input
              v-else-if="editing"
              v-model="draft[field.key]"
              type="text"
              :aria-label="field.label"
              class="h-8 w-auto max-w-full"
              @keydown.enter.prevent="save"
              @keydown.esc.prevent="cancel"
            />
            <span v-else-if="props.modelValue[field.key]" class="break-words">{{
              display(field.key)
            }}</span>
            <span v-else class="text-muted-foreground">—</span>
          </dd>
        </div>
      </dl>
      <p v-if="error" :id="errorId" role="alert" class="mt-2 text-destructive">
        {{ error }}
      </p>
    </div>
    <EditableActions
      v-if="canEdit"
      :editing="editing"
      label="name and life dates"
      @edit="begin"
      @save="save"
      @cancel="cancel"
    />
  </section>
</template>
