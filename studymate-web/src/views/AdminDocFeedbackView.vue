<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import Icon from '../components/Icon.vue'
import ModalDialog from '../components/ModalDialog.vue'
import { adminApi } from '../api'
import { toast } from '../utils/toast'
import { formatDateTime } from '../utils/format'

const loading = ref(true)
const denied = ref(false)
const rows = ref([])
const statusFilter = ref('ALL')
const modalOpen = ref(false)
const editTarget = ref(null)
const saving = ref(false)
const form = reactive({ status: 'OPEN', adminNote: '' })

const STATUS_LABEL = {
  OPEN: '待处理',
  IN_PROGRESS: '处理中',
  RESOLVED: '已解决',
  IGNORED: '已忽略'
}
const STATUS_TONE = {
  OPEN: 'chip-danger',
  IN_PROGRESS: 'chip-warning',
  RESOLVED: 'chip-success',
  IGNORED: 'chip-muted'
}

const filteredRows = computed(() => statusFilter.value === 'ALL' ? rows.value : rows.value.filter((row) => row.status === statusFilter.value))
const counts = computed(() => ({
  total: rows.value.length,
  open: rows.value.filter((row) => row.status === 'OPEN').length,
  inProgress: rows.value.filter((row) => row.status === 'IN_PROGRESS').length,
  resolved: rows.value.filter((row) => row.status === 'RESOLVED').length,
  ignored: rows.value.filter((row) => row.status === 'IGNORED').length
}))

async function loadAll() {
  loading.value = true
  denied.value = false
  try {
    rows.value = await adminApi.docFeedback()
  } catch (error) {
    if (String(error?.message || '').includes('无权')) denied.value = true
  } finally {
    loading.value = false
  }
}

function openHandle(row) {
  editTarget.value = row
  form.status = row.status || 'OPEN'
  form.adminNote = row.adminNote || ''
  modalOpen.value = true
}

async function save() {
  if (!editTarget.value || saving.value) return
  saving.value = true
  try {
    await adminApi.updateDocFeedback(editTarget.value.id, { status: form.status, adminNote: form.adminNote })
    toast.success('资料纠错反馈已更新')
    modalOpen.value = false
    await loadAll()
  } catch {
    /* 统一提示 */
  } finally {
    saving.value = false
  }
}

onMounted(loadAll)
</script>

<template>
  <div class="col" style="gap: 16px">
    <div v-if="denied" class="card card-pad">
      <div class="empty">
        <div class="empty-icon"><Icon name="lock" :size="22" /></div>
        <h4>需要管理员权限</h4>
        <p>资料纠错是管理后台功能，仅管理员可以访问。</p>
      </div>
    </div>

    <template v-else>
      <div class="grid grid-4 fb-stats">
        <div class="fb-stat"><span>反馈总数</span><b>{{ counts.total }}</b><em>所有用户的纠错反馈</em></div>
        <div class="fb-stat warning"><span>待处理</span><b>{{ counts.open }}</b><em>等待管理员核实</em></div>
        <div class="fb-stat"><span>处理中</span><b>{{ counts.inProgress }}</b><em>正在核对资料</em></div>
        <div class="fb-stat success"><span>已解决 / 已忽略</span><b>{{ counts.resolved + counts.ignored }}</b><em>已解决 {{ counts.resolved }} · 已忽略 {{ counts.ignored }}</em></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3><Icon name="alert" :size="16" /> 资料纠错反馈</h3>
          <div class="row" style="gap: 8px">
            <select v-model="statusFilter" class="select" style="width: 135px; padding: 6px 9px; font-size: 12px">
              <option value="ALL">全部状态</option>
              <option v-for="(label, key) in STATUS_LABEL" :key="key" :value="key">{{ label }}</option>
            </select>
            <span class="small muted">{{ filteredRows.length }} 条</span>
          </div>
        </div>
        <div v-if="loading" class="loading-block"><span class="spinner"></span> 加载资料纠错反馈…</div>
        <div v-else-if="!filteredRows.length" class="empty" style="padding: 36px 20px">
          <div class="empty-icon"><Icon name="inbox" :size="22" /></div>
          <h4>{{ rows.length ? '当前筛选下没有反馈' : '暂无资料纠错反馈' }}</h4>
          <p>{{ rows.length ? '可以切换处理状态查看其他反馈。' : '用户在默认资料库中提交纠错后，会出现在这里。' }}</p>
        </div>
        <div v-else class="feedback-list">
          <div v-for="row in filteredRows" :key="row.id" class="feedback-row">
            <div class="feedback-head">
              <span class="chip" :class="STATUS_TONE[row.status] || 'chip-muted'">{{ STATUS_LABEL[row.status] || row.status }}</span>
              <span class="chip chip-warning">{{ row.category }}</span>
              <span v-if="row.pageNo != null" class="chip chip-muted">第 {{ row.pageNo }} 页</span>
              <span class="grow"></span>
              <span class="small muted">#{{ row.id }} · {{ row.nickname || row.username || '用户' }} · {{ formatDateTime(row.createTime) }}</span>
            </div>
            <div class="feedback-doc">
              <Icon name="doc" :size="15" />
              <span>{{ row.docName || '（资料已删除）' }}</span>
              <span v-if="row.course" class="small muted">{{ row.course }}<template v-if="row.chapter"> / {{ row.chapter }}</template></span>
            </div>
            <div class="feedback-content">{{ row.content }}</div>
            <div v-if="row.adminNote" class="feedback-note"><b>管理员备注：</b>{{ row.adminNote }}</div>
            <div class="feedback-actions">
              <span class="small muted">用户 ID {{ row.userId }}</span>
              <span class="grow"></span>
              <button class="btn btn-sm btn-primary" @click="openHandle(row)"><Icon name="edit" :size="14" /> 处理 / 标注</button>
            </div>
          </div>
        </div>
      </div>
    </template>

    <ModalDialog v-model:open="modalOpen" title="处理资料纠错反馈" width="570px">
      <div v-if="editTarget" class="col" style="gap: 12px">
        <div class="answer-box" style="margin-top: 0">
          <div class="label">资料：{{ editTarget.docName || '（资料已删除）' }}<template v-if="editTarget.pageNo != null"> · 第 {{ editTarget.pageNo }} 页</template></div>
          <div class="text" style="white-space: pre-wrap">{{ editTarget.content }}</div>
        </div>
        <label class="field">
          <span>处理状态</span>
          <select v-model="form.status" class="select">
            <option v-for="(label, key) in STATUS_LABEL" :key="key" :value="key">{{ label }}</option>
          </select>
        </label>
        <label class="field">
          <span>管理员备注 / 核实结果</span>
          <textarea v-model="form.adminNote" class="textarea" rows="4" maxlength="1000" placeholder="如：已核对原书第 2 页，将公式中的 n 修正为 n+1；或已确认反馈有误，无需修改。"></textarea>
        </label>
        <div class="small muted" style="line-height: 1.65">备注仅用于记录处理结果；资料内容请到「管理默认资料库」中核对并修正。</div>
      </div>
      <template #footer>
        <button class="btn" @click="modalOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="saving" @click="save">{{ saving ? '保存中…' : '保存处理结果' }}</button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.fb-stats { margin-top: 14px; gap: 10px; }
.fb-stat { border: 1px solid var(--line); border-radius: 12px; padding: 11px 13px; background: #fff; display: flex; flex-direction: column; gap: 3px; }
.fb-stat span { font-size: 11.5px; color: var(--text-3); }
.fb-stat b { font-size: 24px; line-height: 1.1; color: var(--text-1); }
.fb-stat em { font-style: normal; font-size: 10.8px; color: var(--text-3); }
.fb-stat.warning { border-color: #f3dfba; background: #fffdf7; }
.fb-stat.success { border-color: #cdeadd; background: #fbfffd; }
.feedback-list { max-height: 760px; overflow: auto; }
.feedback-row { display: block; padding: 12px 16px; border-bottom: 1px solid var(--line); }
.feedback-row:last-child { border-bottom: 0; }
.feedback-head { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 7px; }
.feedback-doc { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 13px; font-weight: 650; color: var(--text-1); }
.feedback-content { margin-top: 6px; padding: 9px 11px; border: 1px solid #eef0f8; border-radius: 9px; background: #fbfbfe; color: var(--text-2); font-size: 12.5px; line-height: 1.75; white-space: pre-wrap; }
.feedback-note { margin-top: 7px; padding: 6px 9px; border-radius: 7px; background: #f1faf5; color: #176b4a; font-size: 12px; line-height: 1.65; white-space: pre-wrap; }
.feedback-actions { display: flex; align-items: center; gap: 8px; margin-top: 8px; }
</style>
