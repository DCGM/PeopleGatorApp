<script setup lang="ts">
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { useObjectUrl } from '@/composables/object-url'
import { useFaceAlignedCropQuery } from '@/query/faces'
import SearchAttachment from './SearchAttachment.vue'

const props = defineProps<{ faceId: string }>()
defineEmits<{ remove: [] }>()
const crop = useFaceAlignedCropQuery(() => props.faceId, 96)
const url = useObjectUrl(() => crop.data.value)
</script>

<template>
  <SearchAttachment
    label="Face"
    remove-label="Remove search face"
    data-search-face
    :data-face-id="faceId"
    @remove="$emit('remove')"
  >
    <Avatar class="size-5">
      <AvatarImage :src="url" alt="" class="object-cover grayscale" />
      <AvatarFallback class="text-[0.625rem]">F</AvatarFallback>
    </Avatar>
  </SearchAttachment>
</template>
