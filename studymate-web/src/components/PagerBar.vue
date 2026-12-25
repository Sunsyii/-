<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  page: { type: Number, default: 1 },
  pageSize: { type: Number, default: 10 },
  total: { type: Number, default: 0 }
})

const emit = defineEmits(['update:page'])

const pageCount = computed(() => Math.max(1, Math.ceil((props.total || 0) / (props.pageSize || 10))))

const pages = computed(() => {
  const all = pageCount.value
  const currentPage = props.page
  if (all <= 7) return Array.from({ length: all }, (_, i) => i + 1)
  const list = new Set([1, all, currentPage - 1, currentPage, currentPage + 1])
  const result = []
  let last = 0
  for (const num of [...list].filter((n) => n >= 1 && n <= all).sort((a, b) => a - b)) {
    if (last && num - last > 1) result.push('...')
    result.push(num)
    last = num
  }
  return result
})

function go(target) {
  if (target === '...') return
  if (target < 1 || target > pageCount.value || target === props.page) return
  emit('update:page', target)
}
</script>

<template>
  <div class="pager">
    <span class="small muted">共 {{ total }} 条 · 第 {{ page }} / {{ pageCount }} 页</span>
    <div class="pages">
      <button class="page-btn" :disabled="page <= 1" @click="go(page - 1)"><Icon name="left" :size="14" /></button>
      <button
        v-for="(item, index) in pages"
        :key="`${item}-${index}`"
        class="page-btn"
        :class="{ active: item === page }"
        :disabled="item === '...'"
        @click="go(item)"
      >
        {{ item }}
      </button>
      <button class="page-btn" :disabled="page >= pageCount" @click="go(page + 1)"><Icon name="right" :size="14" /></button>
    </div>
  </div>
</template>
