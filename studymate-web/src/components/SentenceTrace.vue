<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  content: { type: String, default: '' },
  sources: { type: Array, default: () => [] },
  activeIndex: { type: Number, default: -1 }
})
const emit = defineEmits(['select'])

const sentences = computed(() => {
  const text = String(props.content || '').replace(/```[\s\S]*?```/g, '')
  const items = []
  for (const rawLine of text.split(/\n+/)) {
    let line = rawLine.trim()
    if (!line || line.startsWith('#') || /^[-*_]{3,}$/.test(line)) continue
    line = line.replace(/^[>\-*+\d.、)）\s]+/, '')
    for (const piece of line.split(/(?<=[。！？!?；;])\s*/)) {
      const sentence = piece.trim()
      if (sentence.length < 8 || !/\[\d{1,3}\]/.test(sentence)) continue
      const parts = []
      let last = 0
      const regex = /\[(\d{1,3})\]/g
      let match
      while ((match = regex.exec(sentence))) {
        if (match.index > last) parts.push({ type: 'text', text: sentence.slice(last, match.index) })
        const index = Number(match[1]) - 1
        parts.push({ type: 'cite', index, valid: index >= 0 && index < props.sources.length, raw: match[0] })
        last = match.index + match[0].length
      }
      if (last < sentence.length) parts.push({ type: 'text', text: sentence.slice(last) })
      items.push({ sentence, parts, citations: parts.filter((part) => part.type === 'cite').map((part) => part.index) })
    }
  }
  return items
})

function isActive(item) {
  return props.activeIndex >= 0 && item.citations.includes(props.activeIndex)
}
</script>

<template>
  <details v-if="sentences.length" class="trace">
    <summary>
      <Icon name="target" :size="13" />
      逐句溯源（{{ sentences.length }} 个引用句）
      <span class="trace-hint">点击引用编号定位来源</span>
    </summary>
    <div class="trace-body">
      <div v-for="(item, index) in sentences" :key="index" class="trace-row" :class="{ active: isActive(item) }">
        <span class="trace-no">{{ String(index + 1).padStart(2, '0') }}</span>
        <div class="trace-text">
          <template v-for="(part, partIndex) in item.parts" :key="partIndex">
            <template v-if="part.type === 'text'">{{ part.text }}</template>
            <button
              v-else
              type="button"
              class="inline-cite"
              :class="{ on: part.valid && activeIndex === part.index, invalid: !part.valid }"
              :disabled="!part.valid"
              :title="part.valid ? `查看来源 [${part.index + 1}]` : '该编号不在来源列表中'"
              @click="part.valid && emit('select', part.index)"
            >[{{ part.index + 1 }}]</button>
          </template>
        </div>
      </div>
    </div>
  </details>
</template>

<style scoped>
.trace { margin-top: 10px; border: 1px solid #e7e8f6; border-radius: 11px; background: #fbfbff; overflow: hidden; }
.trace summary { list-style: none; cursor: pointer; display: flex; align-items: center; gap: 6px; padding: 8px 11px; color: var(--primary-600); font-size: 12px; font-weight: 650; }
.trace summary::-webkit-details-marker { display: none; }
.trace-hint { color: var(--text-3); font-weight: 400; margin-left: auto; }
.trace-body { padding: 2px 9px 9px; display: flex; flex-direction: column; gap: 6px; }
.trace-row { display: flex; gap: 8px; padding: 7px 8px; border-radius: 8px; line-height: 1.72; border: 1px solid transparent; transition: background .16s ease, border-color .16s ease; }
.trace-row.active { background: #eef2ff; border-color: #c7d2fe; }
.trace-no { flex: none; font-size: 10.5px; color: var(--text-3); padding-top: 2px; font-family: Consolas, monospace; }
.trace-text { font-size: 12.8px; color: var(--text-2); }
.inline-cite { border: 0; background: #eef2ff; color: var(--primary-600); border-radius: 5px; padding: 0 4px; margin: 0 1px; font-size: 11.5px; font-weight: 700; cursor: pointer; line-height: 1.45; }
.inline-cite:hover, .inline-cite.on { background: var(--primary); color: #fff; }
.inline-cite.invalid { background: #fff0f0; color: var(--danger); cursor: not-allowed; }
</style>
