<script setup>
import { computed } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'

const props = defineProps({
  text: { type: String, default: '' }
})

marked.setOptions({ gfm: true, breaks: true })

const html = computed(() => {
  const raw = marked.parse(props.text || '')
    .replace(/<table>/g, '<div class="md-table-wrap"><table>')
    .replace(/<\/table>/g, '</table></div>')
  return DOMPurify.sanitize(raw)
})
</script>

<template>
  <div class="md" v-html="html"></div>
</template>

<style scoped>
.md :deep(.md-table-wrap) { margin: 10px 0; overflow-x: auto; border: 1px solid #eceef8; border-radius: 9px; }
.md :deep(.md-table-wrap table) { min-width: 620px; margin: 0; }
.md :deep(.md-table-wrap th) { background: #f6f7fd; white-space: nowrap; }
</style>
