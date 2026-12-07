<script setup lang="ts">
import { X } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

/** One People search attachment as a removable tag (#205). */
defineProps<{ label: string; removeLabel: string }>()
defineEmits<{ remove: [] }>()
</script>

<template>
  <Badge as="small" variant="outline" class="max-w-full gap-1" data-search-attachment>
    <slot />
    <span class="min-w-0 truncate">{{ label }}</span>
    <Button
      type="button"
      variant="ghost"
      size="icon-xs"
      class="rounded-full"
      :aria-label="removeLabel"
      @click="$emit('remove')"
      ><X aria-hidden="true"
    /></Button>
  </Badge>
</template>
