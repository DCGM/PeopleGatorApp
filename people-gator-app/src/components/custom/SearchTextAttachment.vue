<script setup lang="ts">
import { TextQuote } from '@lucide/vue'
import SearchAttachment from './SearchAttachment.vue'

defineProps<{ text: string }>()
defineEmits<{ remove: [] }>()
</script>

<template>
  <SearchAttachment
    :label="text"
    :remove-label="`Remove mention text ${text}`"
    :title="text"
    data-search-text
    @remove="$emit('remove')"
  >
    <TextQuote aria-hidden="true" />
  </SearchAttachment>
</template>
