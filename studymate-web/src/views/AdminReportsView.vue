<script setup>
import { computed, onMounted, ref } from 'vue'
import Icon from '../components/Icon.vue'
import ModalDialog from '../components/ModalDialog.vue'
import { adminApi } from '../api'
import { toast } from '../utils/toast'
import { formatDateTime } from '../utils/format'

const loading = ref(true)
const rows = ref([])
const statusFilter = ref('PENDING')
const modalOpen = ref(false)
const target = ref(null)
const action = ref('IGNORE')
const adminNote = ref('')
const saving = ref(false)

const STATUS_LABEL = { PENDING: '待审核', REMOVED: '已删除内容', IGNORED: '已忽略' }
const STATUS_TONE = { PENDING: 'chip-warning', REMOVED: 'chip-success', IGNORED: 'chip-muted' }

const stats = computed(() => ({
  total: rows.value.length,
  pending: rows.value.filter((row) => row.status === 'PENDING').length,
  removed: rows.value.filter((row) => row.status === 'REMOVED').length,
  ignored: rows.value.filter((row) => row.status === 'IGNORED').length
}))
const filteredRows = computed(() => statusFilter.value === 'ALL' ? rows.value : rows.value.filter((row) => row.status === statusFilter.value))

async function loadReports() {
  loading.value = true
  try {
    rows.value = await adminApi.reports()
  } catch {
    rows.value = []
  } finally {
    loading.value = false
  }
}

function openHandle(row, nextAction) {
  target.value = row
  action.value = nextAction
  adminNote.value = row.adminNote || ''
  modalOpen.value = true
}

async function confirmHandle() {
  if (!target.value || saving.value) return
  saving.value = true
  try {
    await adminApi.handleReport(target.value.id, { action: action.value, adminNote: adminNote.value })
    toast.success(action.value === 'DELETE' ? '已删除被举报内容' : '已忽略该举报')
    modalOpen.value = false
    target.value = null
    await loadReports()
  } catch {
    /* 统一提示 */
  } finally {
    saving.value = false
  }
}

function traceRoute(row) {
  const postId = row.targetPostId || (row.targetType === 'POST' ? row.targetId : null)
  if (!postId) return null
  const query = { post: String(postId) }
  if (row.targetType === 'COMMENT') query.comment = String(row.targetId)
  return { name: 'community', query }
}

onMounted(loadReports)
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="grid grid-4 report-stats">
      <div class="card card-pad report-stat"><span>举报总数</span><b>{{ stats.total }}</b><em>用户提交的内容举报</em></div>
      <div class="card card-pad report-stat warning"><span>待审核</span><b>{{ stats.pending }}</b><em>等待管理员决定</em></div>
      <div class="card card-pad report-stat success"><span>已删除内容</span><b>{{ stats.removed }}</b><em>举报成立并处理</em></div>
      <div class="card card-pad report-stat"><span>已忽略</span><b>{{ stats.ignored }}</b><em>内容保留</em></div>
    </div>

    <div class="card">
      <div class="card-head">
        <h3><Icon name="alert" :size="16" /> 社区举报审核</h3>
        <div class="row" style="gap: 8px">
          <select v-model="statusFilter" class="select" style="width: 135px; padding: 6px 9px; font-size: 12px">
            <option value="ALL">全部状态</option>
            <option value="PENDING">待审核</option>
            <option value="REMOVED">已删除内容</option>
            <option value="IGNORED">已忽略</option>
          </select>
          <button class="btn btn-sm" :disabled="loading" @click="loadReports"><Icon name="refresh" :size="14" /> 刷新</button>
        </div>
      </div>
      <div v-if="loading" class="loading-block"><span class="spinner"></span> 加载举报记录…</div>
      <div v-else-if="!filteredRows.length" class="empty" style="padding: 36px 20px">
        <div class="empty-icon"><Icon name="inbox" :size="22" /></div>
        <h4>{{ rows.length ? '当前筛选下没有举报' : '暂无内容举报' }}</h4>
        <p>{{ rows.length ? '可以切换状态查看其他举报。' : '用户在社区中举报帖子或评论后，会出现在这里等待审核。' }}</p>
      </div>
      <div v-else class="report-list">
        <div v-for="row in filteredRows" :key="row.id" class="report-row">
          <div class="report-head">
            <span class="chip" :class="STATUS_TONE[row.status] || 'chip-muted'">{{ STATUS_LABEL[row.status] || row.status }}</span>
            <span class="chip" :class="row.targetType === 'POST' ? 'chip-primary' : 'chip-warning'">{{ row.targetType === 'POST' ? '帖子' : '评论' }}</span>
            <span class="small muted">{{ row.reason }}</span>
            <span class="grow"></span>
            <span class="small muted">#{{ row.id }} · {{ formatDateTime(row.createTime) }}</span>
          </div>
          <div class="report-target">
            <Icon name="doc" :size="15" />
            <b>{{ row.targetType === 'POST' ? (row.targetTitle || '（无标题）') : '被举报评论' }}</b>
            <span class="small muted">作者：{{ row.targetAuthorName || '未知用户' }}</span>
          </div>
          <div class="report-excerpt-label small muted">被举报{{ row.targetType === 'POST' ? '帖子' : '评论' }}内容</div>
          <div class="report-excerpt">{{ row.targetExcerpt || '（原内容为空）' }}</div>
          <div v-if="row.detail" class="report-detail"><b>举报说明：</b>{{ row.detail }}</div>
          <div class="report-meta">
            <span>举报人：{{ row.reporterName || '未知用户' }}</span>
            <span v-if="row.adminNote">管理员备注：{{ row.adminNote }}</span>
          </div>
          <div class="report-actions">
            <router-link v-if="row.targetExists && traceRoute(row)" class="btn btn-sm" :to="traceRoute(row)">
              <Icon name="eye" :size="14" /> 查看被举报{{ row.targetType === 'POST' ? '帖子' : '评论' }}
            </router-link>
            <span v-else class="small muted">原内容已删除</span>
            <template v-if="row.status === 'PENDING'">
            <button class="btn btn-sm btn-danger" @click="openHandle(row, 'DELETE')"><Icon name="trash" :size="14" /> 删除被举报内容</button>
            <button class="btn btn-sm" @click="openHandle(row, 'IGNORE')">忽略举报</button>
            </template>
          </div>
          <div v-if="row.status !== 'PENDING'" class="report-handled small muted">
            {{ STATUS_LABEL[row.status] }}{{ row.handlerName ? ` · 处理人：${row.handlerName}` : '' }}{{ row.handleTime ? ` · ${formatDateTime(row.handleTime)}` : '' }}
          </div>
        </div>
      </div>
    </div>

    <ModalDialog v-model:open="modalOpen" :title="action === 'DELETE' ? '删除被举报内容' : '忽略举报'" width="520px">
      <div v-if="target" class="col" style="gap: 12px">
        <div class="answer-box" style="margin: 0">
          <div class="label">{{ target.targetType === 'POST' ? '被举报帖子' : '被举报评论' }} · {{ target.targetAuthorName || '未知用户' }}</div>
          <div class="text" style="white-space: pre-wrap">{{ target.targetType === 'POST' ? target.targetTitle : target.targetExcerpt }}</div>
        </div>
        <p v-if="action === 'DELETE'" style="line-height: 1.75; margin: 0">确认删除该{{ target.targetType === 'POST' ? '帖子及其全部评论' : '评论' }}吗？删除后不可恢复。</p>
        <p v-else style="line-height: 1.75; margin: 0">确认忽略这条举报吗？原内容将保持显示。</p>
        <label class="field">
          <span>处理备注（可选）</span>
          <textarea v-model="adminNote" class="textarea" rows="3" maxlength="500" placeholder="如：经核实为不友善言论，删除处理；或举报理由不成立。"></textarea>
        </label>
      </div>
      <template #footer>
        <button class="btn" @click="modalOpen = false">取消</button>
        <button class="btn" :class="action === 'DELETE' ? 'btn-danger' : 'btn-primary'" :disabled="saving" @click="confirmHandle">
          {{ saving ? '处理中…' : (action === 'DELETE' ? '确认删除' : '确认忽略') }}
        </button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.report-stats { gap: 10px; }
.report-stat { display: flex; flex-direction: column; gap: 3px; }
.report-stat span { color: var(--text-3); font-size: 11.5px; }
.report-stat b { font-size: 24px; line-height: 1.1; }
.report-stat em { color: var(--text-3); font-size: 10.8px; font-style: normal; }
.report-stat.warning { border-color: #f3dfba; background: #fffdf7; }
.report-stat.success { border-color: #cdeadd; background: #fbfffd; }
.report-list { max-height: 760px; overflow: auto; }
.report-row { padding: 13px 16px; border-bottom: 1px solid var(--line); }
.report-row:last-child { border-bottom: 0; }
.report-head { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-bottom: 8px; }
.report-target { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: 13px; color: var(--text-1); }
.report-excerpt { margin-top: 6px; padding: 9px 11px; border: 1px solid #eef0f8; border-radius: 9px; background: #fbfbfe; color: var(--text-2); font-size: 12.5px; line-height: 1.75; white-space: pre-wrap; word-break: break-word; }
.report-excerpt-label { margin-top: 7px; }
.report-detail { margin-top: 7px; color: var(--text-2); font-size: 12.5px; line-height: 1.7; white-space: pre-wrap; }
.report-meta { display: flex; align-items: center; gap: 6px 16px; flex-wrap: wrap; margin-top: 7px; color: var(--text-3); font-size: 11.5px; }
.report-actions { display: flex; align-items: center; gap: 8px; margin-top: 9px; }
.report-handled { margin-top: 8px; }
</style>
