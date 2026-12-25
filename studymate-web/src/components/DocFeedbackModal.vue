<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
import ModalDialog from './ModalDialog.vue'
import { docFeedbackApi } from '../api'
import { toast } from '../utils/toast'

const props = defineProps({
  open: { type: Boolean, default: false },
  doc: { type: Object, default: null }
})
const emit = defineEmits(['update:open', 'submitted'])

const CATEGORIES = ['内容错误', '表述不清', '内容缺失', '资料过时', '其他']
const show = computed({
  get: () => props.open,
  set: (value) => emit('update:open', value)
})
const category = ref('')
const content = ref('')
const pageNo = ref('')
const saving = ref(false)

watch(
  () => props.open,
  (value) => {
    if (value) {
      category.value = ''
      content.value = ''
      pageNo.value = ''
    }
  }
)

async function submit() {
  if (!props.doc) return
  if (!category.value) {
    toast.info('请选择错误类型')
    return
  }
  const text = content.value.trim()
  if (!text) {
    toast.info('请填写需要纠正的内容')
    return
  }
  saving.value = true
  try {
    await docFeedbackApi.submit({
      docId: props.doc.docId,
      category: category.value,
      content: text,
      pageNo: pageNo.value === '' ? null : Number(pageNo.value)
    })
    toast.success('纠错反馈已提交，管理员会核实处理')
    show.value = false
    emit('submitted')
  } catch {
    /* 统一错误提示 */
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ModalDialog v-model:open="show" title="反馈默认资料库错误" width="550px">
    <div class="col" style="gap: 13px">
      <div class="fb-doc">
        <Icon name="book" :size="16" />
        <div class="grow" style="min-width: 0">
          <b>{{ doc?.fileName || '默认资料库资料' }}</b>
          <div class="small muted" style="margin-top: 3px">反馈将提交给管理员核实，不会直接修改资料内容。</div>
        </div>
      </div>

      <div class="field">
        <label>问题类型</label>
        <div class="fb-cats">
          <button
            v-for="item in CATEGORIES"
            :key="item"
            type="button"
            class="fb-cat"
            :class="{ on: category === item }"
            @click="category = item"
          >{{ item }}</button>
        </div>
      </div>

      <label class="field">
        <span>页码（可选）</span>
        <input v-model="pageNo" type="number" min="0" max="10000" class="input" placeholder="例如 12" />
      </label>

      <label class="field">
        <span>问题描述 / 建议修改内容</span>
        <textarea
          v-model="content"
          class="textarea"
          rows="5"
          maxlength="1000"
          placeholder="请写明错误位置、原文内容、正确说法或建议修改方式，方便管理员核对。"
        ></textarea>
        <span class="small muted">{{ content.length }} / 1000</span>
      </label>
    </div>
    <template #footer>
      <button class="btn" @click="show = false">取消</button>
      <button class="btn btn-primary" :disabled="saving || !category || !content.trim()" @click="submit">
        {{ saving ? '提交中…' : '提交纠错反馈' }}
      </button>
    </template>
  </ModalDialog>
</template>

<style scoped>
.fb-doc { display: flex; align-items: flex-start; gap: 9px; padding: 10px 12px; border-radius: 11px; background: #f6fbf8; border: 1px solid #dcf2e7; color: #1f6348; }
.fb-cats { display: flex; flex-wrap: wrap; gap: 7px; }
.fb-cat { padding: 6px 11px; border: 1px solid var(--line); border-radius: 999px; background: #fff; color: var(--text-2); font-size: 12px; cursor: pointer; }
.fb-cat:hover { border-color: #b7bdf5; color: var(--primary-600); }
.fb-cat.on { border-color: #8b96f3; background: #eef2ff; color: var(--primary-600); font-weight: 650; }
</style>
