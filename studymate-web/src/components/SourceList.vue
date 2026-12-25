<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  sources: { type: Array, default: () => [] },
  activeIndex: { type: Number, default: -1 }
})
const emit = defineEmits(['select'])

const openIndex = ref(-1)
const docFilter = ref('')
const docNames = computed(() => [...new Set(props.sources.map((source) => source.docName).filter(Boolean))])
const visibleSources = computed(() =>
  props.sources
    .map((source, index) => ({ source, index }))
    .filter((entry) => !docFilter.value || entry.source.docName === docFilter.value)
)

watch(
  () => props.activeIndex,
  (value) => {
    if (value >= 0) openIndex.value = value
  }
)

watch(
  () => props.sources,
  () => {
    if (docFilter.value && !props.sources.some((source) => source.docName === docFilter.value)) docFilter.value = ''
  }
)

function toggle(index) {
  openIndex.value = openIndex.value === index ? -1 : index
  emit('select', index)
}
</script>

<template>
  <div v-if="sources.length" class="sources">
    <div class="source-caption">
      <Icon name="book" :size="13" />
      <span>引用来源（{{ sources.length }}）</span>
      <span class="muted">点击可展开原文片段</span>
      <select v-if="docNames.length > 1" v-model="docFilter" class="source-filter" title="按来源资料筛选">
        <option value="">全部资料</option>
        <option v-for="name in docNames" :key="name" :value="name">{{ name }}</option>
      </select>
    </div>
    <div
      v-for="entry in visibleSources"
      :key="`${entry.source.docId}-${entry.index}`"
      class="source"
      :class="{ active: activeIndex === entry.index, direct: entry.source.evidenceLevel === '直接依据' }"
    >
      <button type="button" class="source-head" @click="toggle(entry.index)">
        <span class="cite">[{{ entry.index + 1 }}]</span>
        <Icon name="doc" :size="14" />
        <span class="source-name">{{ entry.source.docName }}</span>
        <span v-if="entry.source.page" class="muted small">第 {{ entry.source.page }} 页</span>
        <span v-if="entry.source.evidenceLevel" class="evidence" :class="{ direct: entry.source.evidenceLevel === '直接依据' }">
          {{ entry.source.evidenceLevel }}
        </span>
        <span v-if="entry.source.version" class="version">v{{ entry.source.version }}</span>
        <span class="grow"></span>
        <Icon :name="openIndex === entry.index || activeIndex === entry.index ? 'close' : 'eye'" :size="13" />
      </button>
      <div v-if="openIndex === entry.index || activeIndex === entry.index" class="snippet">
        <div v-if="entry.source.heading" class="source-heading">{{ entry.source.heading }}</div>
        <div class="source-text">{{ entry.source.content || entry.source.snippet }}</div>
        <div v-if="entry.source.snippet && entry.source.content && entry.source.content.length > entry.source.snippet.length" class="source-foot">
          已显示完整检索片段
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.source-caption { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-3); margin-bottom: 2px; }
.source-filter { margin-left: auto; width: auto; max-width: 230px; padding: 2px 6px; border: 1px solid var(--line); border-radius: 6px; background: #fff; color: var(--text-2); font-size: 11px; }
.source { transition: border-color .16s ease, box-shadow .16s ease, background .16s ease; }
.source.active { border-color: #a5b4fc; background: #f5f3ff; box-shadow: 0 0 0 3px rgba(99, 102, 241, .10); }
.source.direct { border-left: 3px solid #7c8cff; }
.source-head { width: 100%; display: flex; align-items: center; gap: 7px; padding: 9px 11px; border: 0; background: transparent; color: var(--text-2); font-size: 12.6px; font-weight: 600; text-align: left; cursor: pointer; }
.source-head:hover { background: rgba(99, 102, 241, .05); }
.source-head .cite { color: var(--primary-600); flex: none; }
.source-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.evidence { font-size: 10.5px; padding: 1px 7px; border-radius: 999px; background: #eef2ff; color: #5563c9; font-weight: 600; flex: none; }
.evidence.direct { background: #e7f7ef; color: #14724b; }
.version { font-size: 10.5px; padding: 1px 6px; border-radius: 6px; background: #f1f2f8; color: var(--text-3); flex: none; }
.source-heading { font-size: 11.5px; color: var(--primary-600); font-weight: 650; margin-bottom: 5px; }
.source-text { white-space: pre-wrap; word-break: break-word; }
.source-foot { margin-top: 6px; color: var(--text-3); font-size: 11px; }
</style>
