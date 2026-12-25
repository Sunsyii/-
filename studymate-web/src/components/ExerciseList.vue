<script setup>
import { reactive, ref } from 'vue'
import Icon from './Icon.vue'
import MarkdownText from './MarkdownText.vue'
import { generateApi } from '../api'
import { toast } from '../utils/toast'
import { QUESTION_TYPE_LABEL } from '../utils/format'

const props = defineProps({
  exercises: { type: Array, default: () => [] },
  // 传了 recordId 才显示「掌握反馈」按钮（D6），反馈数据用于薄弱知识点统计
  recordId: { type: [Number, String], default: null }
})

const revealed = reactive({})
const feedback = reactive({})
const submitting = ref(0)

function toggle(no) {
  revealed[no] = !revealed[no]
}

const LETTERS = ['A', 'B', 'C', 'D', 'E', 'F']

function correctIndex(item) {
  if (!Array.isArray(item.options) || !item.options.length) return -1
  const answer = String(item.answer || '').trim()
  if (/^[A-Fa-f]$/.test(answer)) return LETTERS.indexOf(answer.toUpperCase())
  const index = item.options.findIndex((option) => String(option).trim() === answer)
  return index
}

async function mark(no, isMastered) {
  if (!props.recordId) return
  submitting.value = no
  try {
    await generateApi.feedback({ recordId: Number(props.recordId), no, isMastered })
    feedback[no] = isMastered
    toast.success(isMastered ? '已标记为掌握' : '已标记为未掌握，将用于薄弱点分析')
  } finally {
    submitting.value = 0
  }
}
</script>

<template>
  <div>
    <div v-for="item in exercises" :key="item.no" class="exercise">
      <div class="q-head">
        <div class="q-no">{{ item.no }}</div>
        <span class="chip" :class="item.type === 'choice' ? 'chip-primary' : 'chip-info'">
          {{ item.type === 'choice' ? '选择题' : '简答题' }}
        </span>
        <span class="grow"></span>
        <button class="btn btn-sm btn-ghost" @click="toggle(item.no)">
          <Icon name="eye" :size="14" />
          {{ revealed[item.no] ? '收起答案' : '查看答案' }}
        </button>
      </div>

      <div class="q-text">{{ item.question }}</div>

      <div v-if="Array.isArray(item.options) && item.options.length" class="options">
        <div
          v-for="(option, index) in item.options"
          :key="index"
          class="option"
          :class="{ correct: revealed[item.no] && index === correctIndex(item) }"
        >
          <span class="tag">{{ LETTERS[index] }}</span>
          <span>{{ option }}</span>
        </div>
      </div>

      <div v-if="revealed[item.no]" class="answer-box">
        <div class="label">参考答案</div>
        <div class="text">
          <MarkdownText :text="item.answer || '（无）'" />
        </div>
        <template v-if="item.explanation">
          <div class="label" style="margin-top: 10px">解析</div>
          <div class="text">
            <MarkdownText :text="item.explanation" />
          </div>
        </template>
      </div>

      <div v-if="recordId" class="feedback-row">
        <span class="small muted">这道题掌握了吗？</span>
        <button
          class="fb-btn"
          :class="{ 'on-ok': feedback[item.no] === true }"
          :disabled="submitting === item.no"
          @click="mark(item.no, true)"
        >
          <Icon name="check" :size="13" /> 已掌握
        </button>
        <button
          class="fb-btn"
          :class="{ 'on-bad': feedback[item.no] === false }"
          :disabled="submitting === item.no"
          @click="mark(item.no, false)"
        >
          <Icon name="close" :size="13" /> 未掌握
        </button>
      </div>
    </div>
  </div>
</template>
