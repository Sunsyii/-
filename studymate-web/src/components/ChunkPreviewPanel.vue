<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { docApi } from '../api'

const props = defineProps({
  docId: { type: [Number, String], required: true }
})

const strategy = ref('structure')
const chunkSize = ref(700)
const chunkOverlap = ref(120)
const loading = ref(false)
const loaded = ref(false)
const data = ref(null)
const expanded = ref(-1)

const strategies = [
  { value: 'stored', label: '当前已入库分块' },
  { value: 'structure', label: '结构感知（标题路径）' },
  { value: 'paragraph', label: '段落聚合' },
  { value: 'fixed', label: '固定窗口' }
]

const previewStats = computed(() => data.value?.stats || {})
const currentStats = computed(() => data.value?.currentStats || {})
const chunks = computed(() => data.value?.chunks || [])

async function load() {
  if (!props.docId) return
  loading.value = true
  try {
    const payload = {
      strategy: strategy.value,
      chunkSize: Number(chunkSize.value) || 700,
      chunkOverlap: Number(chunkOverlap.value) || 0
    }
    data.value = await docApi.previewChunks(props.docId, payload)
    loaded.value = true
    expanded.value = -1
  } catch {
    /* 统一提示 */
  } finally {
    loading.value = false
  }
}

function applyStrategy(value) {
  strategy.value = value
}

watch(
  () => props.docId,
  () => {
    loaded.value = false
    data.value = null
    load()
  },
  { immediate: true }
)
</script>

<template>
  <div class="chunk-panel">
    <div class="chunk-controls">
      <label class="field compact">
        <span>分块策略</span>
        <select class="select" :value="strategy" @change="applyStrategy($event.target.value)">
          <option v-for="item in strategies" :key="item.value" :value="item.value">{{ item.label }}</option>
        </select>
      </label>
      <label class="field compact">
        <span>目标长度（字）</span>
        <input v-model.number="chunkSize" class="input" type="number" min="120" max="3000" step="50" />
      </label>
      <label class="field compact">
        <span>重叠（字）</span>
        <input v-model.number="chunkOverlap" class="input" type="number" min="0" max="900" step="20" />
      </label>
      <button class="btn btn-primary" :disabled="loading" @click="load">
        <span v-if="loading" class="spinner light"></span>
        <Icon v-else name="lab" :size="14" />
        {{ loading ? '计算中…' : '生成对比' }}
      </button>
    </div>

    <div v-if="loaded" class="chunk-stats">
      <div class="stat-box">
        <div class="stat-label">当前入库</div>
        <div class="stat-main">{{ currentStats.chunkCount || 0 }} <span>块</span></div>
        <div class="stat-sub">平均 {{ currentStats.avgChars || 0 }} 字 · 带标题 {{ currentStats.headingChunks || 0 }} 块</div>
      </div>
      <div class="stat-arrow"><Icon name="right" :size="16" /></div>
      <div class="stat-box preview">
        <div class="stat-label">{{ strategies.find((s) => s.value === data?.strategy)?.label || data?.strategy }}</div>
        <div class="stat-main">{{ previewStats.chunkCount || 0 }} <span>块</span></div>
        <div class="stat-sub">平均 {{ previewStats.avgChars || 0 }} 字 · 最短 {{ previewStats.minChars || 0 }} / 最长 {{ previewStats.maxChars || 0 }}</div>
      </div>
    </div>

    <div v-if="loaded && chunks.length" class="chunk-list">
      <div v-for="(chunk, index) in chunks" :key="`${data.strategy}-${index}`" class="chunk-row">
        <button type="button" class="chunk-head" @click="expanded = expanded === index ? -1 : index">
          <span class="chunk-index">#{{ index + 1 }}</span>
          <span class="chip chip-muted">第 {{ chunk.page ?? '—' }} 页</span>
          <span class="chunk-heading">{{ chunk.heading || '无标题路径' }}</span>
          <span class="grow"></span>
          <span class="muted small">{{ chunk.text.length }} 字</span>
          <Icon :name="expanded === index ? 'close' : 'eye'" :size="14" />
        </button>
        <div v-if="expanded === index" class="chunk-text">{{ chunk.text }}</div>
      </div>
    </div>
    <div v-else-if="loaded" class="answer-box">该策略没有生成有效分块，请检查文档文本或调整参数。</div>
  </div>
</template>

<style scoped>
.chunk-panel { display: flex; flex-direction: column; gap: 13px; }
.chunk-controls { display: flex; align-items: flex-end; gap: 10px; flex-wrap: wrap; }
.field.compact { display: flex; flex-direction: column; gap: 5px; font-size: 12px; color: var(--text-2); }
.field.compact .select { min-width: 190px; }
.field.compact .input { width: 110px; }
.chunk-stats { display: flex; align-items: stretch; gap: 10px; }
.stat-box { flex: 1; border: 1px solid var(--line); border-radius: 12px; padding: 11px 13px; background: #fbfbfe; }
.stat-box.preview { border-color: #c7d2fe; background: #f5f7ff; }
.stat-arrow { display: flex; align-items: center; color: var(--text-3); }
.stat-label { font-size: 11.5px; color: var(--text-3); margin-bottom: 4px; }
.stat-main { font-size: 22px; font-weight: 750; color: var(--text-1); line-height: 1.1; }
.stat-main span { font-size: 12px; font-weight: 500; color: var(--text-3); }
.stat-sub { margin-top: 5px; font-size: 11.5px; color: var(--text-3); line-height: 1.5; }
.chunk-list { max-height: 420px; overflow: auto; display: flex; flex-direction: column; gap: 7px; padding-right: 3px; }
.chunk-row { flex: 0 0 auto; border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.chunk-head { width: 100%; display: flex; align-items: center; gap: 7px; padding: 8px 10px; border: 0; background: #fbfbfe; cursor: pointer; text-align: left; color: var(--text-2); }
.chunk-head:hover { background: #f3f4ff; }
.chunk-index { font-family: Consolas, monospace; font-weight: 700; color: var(--primary-600); font-size: 12px; }
.chunk-heading { font-size: 12.3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 340px; }
.chunk-text { padding: 10px 12px; white-space: pre-wrap; word-break: break-word; line-height: 1.75; font-size: 12.6px; color: var(--text-2); border-top: 1px dashed var(--line); max-height: 250px; overflow: auto; }
@media (max-width: 760px) { .chunk-stats { flex-direction: column; } .stat-arrow { display: none; } }
</style>
