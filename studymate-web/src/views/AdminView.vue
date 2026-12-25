<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../components/Icon.vue'
import ModalDialog from '../components/ModalDialog.vue'
import AdminDocFeedbackView from './AdminDocFeedbackView.vue'
import AdminReportsView from './AdminReportsView.vue'
import { adminApi, evalApi } from '../api'
import { auth } from '../store/auth'
import { toast } from '../utils/toast'
import { formatDateTime } from '../utils/format'

const route = useRoute()
const tab = ref('badcase')
const loading = ref(true)
const denied = ref(false)
const badcases = ref([])
const stats = ref(null)
const users = ref([])
const system = ref(null)
const statusFilter = ref('ALL')
const updateBusy = ref(false)
const modalOpen = ref(false)
const editTarget = ref(null)
const editForm = reactive({ status: 'OPEN', adminNote: '' })
const roleBusy = ref(null)
const userEditOpen = ref(false)
const userEditTarget = ref(null)
const userEditSaving = ref(false)
const userEditForm = reactive({ nickname: '', email: '', major: '', grade: '', banned: false })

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

const filteredBadcases = computed(() => {
  if (statusFilter.value === 'ALL') return badcases.value
  return badcases.value.filter((item) => item.status === statusFilter.value)
})

const recentActivities = computed(() => {
  return [...badcases.value]
    .sort((a, b) => String(b.updateTime || b.createTime || '').localeCompare(String(a.updateTime || a.createTime || '')))
    .slice(0, 6)
})

async function loadAll() {
  loading.value = true
  denied.value = false
  try {
    const [rows, statData, userRows, systemData] = await Promise.all([
      adminApi.badcases(), adminApi.stats(), adminApi.users(), adminApi.system()
    ])
    badcases.value = rows || []
    stats.value = statData || {}
    users.value = userRows || []
    system.value = systemData || {}
  } catch (error) {
    if (String(error?.message || '').includes('无权')) denied.value = true
  } finally {
    loading.value = false
  }
}

function openHandle(row) {
  editTarget.value = row
  editForm.status = row.status || 'OPEN'
  editForm.adminNote = row.adminNote || ''
  modalOpen.value = true
}

async function saveHandle() {
  if (!editTarget.value) return
  updateBusy.value = true
  try {
    await adminApi.updateFeedback(editTarget.value.id, { status: editForm.status, adminNote: editForm.adminNote })
    toast.success('badcase 处理状态已更新')
    modalOpen.value = false
    await loadAll()
  } catch {
    /* 统一提示 */
  } finally {
    updateBusy.value = false
  }
}

async function addToEval(row) {
  if (!row.question) {
    toast.info('该反馈没有可用的原始问题')
    return
  }
  try {
    const answerable = !String(row.reason || '').includes('拒答')
    await evalApi.addSample({
      question: row.question,
      expectedDocId: null,
      expectedKeywords: [],
      expectedAnswer: '',
      answerable,
      category: 'badcase'
    })
    toast.success('已回流到评测集（可在“评测与实验”中查看）')
  } catch {
    /* 统一提示 */
  }
}

async function changeRole(user, role) {
  if (!role || role === user.role) return
  roleBusy.value = user.userId
  try {
    await adminApi.updateRole(user.userId, role)
    user.role = role
    toast.success(`已将 ${user.username} 设为 ${role === 'ADMIN' ? '管理员' : '普通用户'}`)
  } catch {
    /* 统一提示；下拉框恢复由 loadAll 处理 */
    await loadAll()
  } finally {
    roleBusy.value = null
  }
}

function isBanned(user) {
  return user?.banned === 1 || user?.banned === true
}

function canToggleBan(user) {
  return !!user && user.role !== 'ADMIN' && user.userId !== auth.user?.userId
}

function openUserEdit(user) {
  userEditTarget.value = user
  userEditForm.nickname = user.nickname || ''
  userEditForm.email = user.email || ''
  userEditForm.major = user.major || ''
  userEditForm.grade = user.grade || ''
  userEditForm.banned = isBanned(user)
  userEditOpen.value = true
}

async function saveUserEdit() {
  if (!userEditTarget.value || userEditSaving.value) return
  userEditSaving.value = true
  try {
    await adminApi.updateUser(userEditTarget.value.userId, { ...userEditForm })
    toast.success('用户信息已更新')
    userEditOpen.value = false
    userEditTarget.value = null
    await loadAll()
  } catch {
    /* 统一提示 */
  } finally {
    userEditSaving.value = false
  }
}

async function toggleUserBan(user) {
  if (!canToggleBan(user)) return
  const next = !isBanned(user)
  const message = next
    ? `确定封禁用户「${user.nickname || user.username}」吗？封禁后该用户将无法登录。`
    : `确定解除用户「${user.nickname || user.username}」的封禁吗？`
  if (!window.confirm(message)) return
  roleBusy.value = user.userId
  try {
    await adminApi.updateUser(user.userId, { banned: next })
    toast.success(next ? '用户已封禁' : '用户已解除封禁')
    await loadAll()
  } catch {
    /* 统一提示 */
  } finally {
    roleBusy.value = null
  }
}

function docCountText(id) {
  return `${id ?? 0}`
}

onMounted(() => {
  const requested = String(route.query.tab || '')
  if (['badcase', 'docFeedback', 'reports', 'users', 'system'].includes(requested)) tab.value = requested
  loadAll()
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <div v-if="denied" class="card card-pad">
      <div class="empty">
        <div class="empty-icon"><Icon name="lock" :size="22" /></div>
        <h4>需要管理员权限</h4>
        <p>当前账号没有管理后台权限。如需使用管理功能，请联系系统管理员。</p>
      </div>
    </div>

    <template v-else>
      <div class="card card-pad admin-hero">
        <div class="row" style="justify-content: flex-end; align-items: center; flex-wrap: wrap; gap: 10px">
          <div class="row" style="gap: 8px">
            <router-link class="btn btn-sm" :to="{ name: 'adminSharedDocs' }">
              <Icon name="book" :size="14" /> 管理默认资料库
            </router-link>
            <button class="btn btn-sm" :disabled="loading" @click="loadAll"><Icon name="refresh" :size="14" /> 刷新</button>
          </div>
        </div>
        <div class="grid grid-4 hero-stats">
          <div class="hero-stat"><span>反馈总数</span><b>{{ stats?.total ?? 0 }}</b><em>含有用 / 无用</em></div>
          <div class="hero-stat"><span>有用率</span><b>{{ stats?.usefulRate ?? 0 }}<small>%</small></b><em>有用 {{ stats?.useful ?? 0 }} 条</em></div>
          <div class="hero-stat warning"><span>待处理 badcase</span><b>{{ stats?.open ?? 0 }}</b><em>处理中 {{ stats?.inProgress ?? 0 }} 条</em></div>
          <div class="hero-stat success"><span>已解决 / 忽略</span><b>{{ (stats?.resolved ?? 0) + (stats?.ignored ?? 0) }}</b><em>已解决 {{ stats?.resolved ?? 0 }} · 忽略 {{ stats?.ignored ?? 0 }}</em></div>
        </div>
      </div>

      <div class="tabs" style="align-self: flex-start">
        <button class="tab" :class="{ active: tab === 'badcase' }" @click="tab = 'badcase'"><Icon name="alert" :size="14" /> 问答反馈（{{ stats?.open ?? 0 }}）</button>
        <button class="tab" :class="{ active: tab === 'docFeedback' }" @click="tab = 'docFeedback'"><Icon name="doc" :size="14" /> 资料纠错</button>
        <button class="tab" :class="{ active: tab === 'reports' }" @click="tab = 'reports'"><Icon name="alert" :size="14" /> 举报审核</button>
        <button class="tab" :class="{ active: tab === 'users' }" @click="tab = 'users'"><Icon name="user" :size="14" /> 用户与权限</button>
        <button class="tab" :class="{ active: tab === 'system' }" @click="tab = 'system'"><Icon name="settings" :size="14" /> 模型服务与系统</button>
      </div>

      <div v-if="loading" class="card loading-block"><span class="spinner"></span> 加载运营数据…</div>

      <!-- badcase 池 -->
      <div v-else-if="tab === 'badcase'" class="card">
        <div class="card-head">
          <h3><Icon name="alert" :size="16" /> 学生反馈与 badcase 池</h3>
          <div class="row" style="gap: 8px">
            <select v-model="statusFilter" class="select" style="width: 130px; padding: 6px 9px; font-size: 12px">
              <option value="ALL">全部状态</option>
              <option v-for="(label, key) in STATUS_LABEL" :key="key" :value="key">{{ label }}</option>
            </select>
            <span class="small muted">{{ filteredBadcases.length }} 条</span>
          </div>
        </div>
        <div v-if="!filteredBadcases.length" class="empty">
          <div class="empty-icon"><Icon name="inbox" :size="22" /></div>
          <h4>暂无反馈</h4>
          <p>学生在问答回答下方点击“无用 / 纠错”并提交后，会出现在这里。</p>
        </div>
        <div v-else class="badcase-list">
          <div v-for="row in filteredBadcases" :key="row.id" class="badcase-row">
            <div class="badcase-head">
              <span class="chip" :class="STATUS_TONE[row.status] || 'chip-muted'">{{ STATUS_LABEL[row.status] || row.status }}</span>
              <span class="chip chip-warning">{{ row.rating === 'useless' ? '无用 / 纠错' : '有用' }}</span>
              <div class="grow"></div>
              <span class="small muted">#{{ row.id }} · {{ row.username || row.nickname || '学生' }} · {{ formatDateTime(row.createTime) }}</span>
            </div>
            <div class="badcase-question">{{ row.question || '（未找到原始问题）' }}</div>
            <div class="badcase-answer">{{ row.answer || '—' }}</div>
            <div class="badcase-meta">
              <span v-if="row.reason" class="reason-tag"><Icon name="alert" :size="12" /> {{ row.reason }}</span>
              <span v-if="row.correction" class="correction-tag"><b>引用纠错：</b>{{ row.correction }}</span>
              <span v-if="row.adminNote" class="note-tag"><b>处理备注：</b>{{ row.adminNote }}</span>
            </div>
            <div class="row badcase-actions">
              <span class="small muted">模型：{{ row.model || '—' }}</span>
              <span class="grow"></span>
              <button class="btn btn-sm" :disabled="!row.question" @click="addToEval(row)"><Icon name="target" :size="14" /> 回流评测集</button>
              <button class="btn btn-sm btn-primary" @click="openHandle(row)"><Icon name="edit" :size="14" /> 处理 / 标注</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 用户与权限 -->
      <div v-else-if="tab === 'users'" class="card">
        <div class="card-head">
          <h3><Icon name="user" :size="16" /> 用户与权限管理</h3>
          <span class="small muted">管理系统用户与角色权限</span>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead><tr><th>用户</th><th>昵称 / 邮箱</th><th>专业 / 年级</th><th>资料 / 提问 / 记录</th><th>注册时间</th><th>角色</th><th>状态 / 操作</th></tr></thead>
            <tbody>
              <tr v-for="user in users" :key="user.userId">
                <td><b>{{ user.username }}</b><div class="small muted">ID {{ user.userId }}</div></td>
                <td>{{ user.nickname || '—' }}<div class="small muted">{{ user.email || '未填写邮箱' }}</div></td>
                <td>{{ user.major || '—' }}<div class="small muted">{{ user.grade || '未填写年级' }}</div></td>
                <td><span class="count-pill">{{ docCountText(user.docCount) }}</span> / <span class="count-pill">{{ docCountText(user.questionCount) }}</span> / <span class="count-pill">{{ docCountText(user.recordCount) }}</span></td>
                <td class="small muted">{{ formatDateTime(user.createTime) }}</td>
                <td>
                  <select class="select role-select" :value="user.role || 'USER'" :disabled="roleBusy === user.userId" @change="changeRole(user, $event.target.value)">
                    <option value="USER">USER · 普通用户</option>
                    <option value="ADMIN">ADMIN · 管理员</option>
                  </select>
                </td>
                <td>
                  <div class="row" style="gap: 6px; flex-wrap: wrap">
                    <span class="chip" :class="isBanned(user) ? 'chip-danger' : 'chip-success'">{{ isBanned(user) ? '已封禁' : '正常' }}</span>
                    <button class="btn btn-sm" @click="openUserEdit(user)"><Icon name="edit" :size="13" /> 编辑</button>
                    <button
                      v-if="canToggleBan(user)"
                      class="btn btn-sm"
                      :class="{ 'btn-danger': !isBanned(user) }"
                      :disabled="roleBusy === user.userId"
                      @click="toggleUserBan(user)"
                    >{{ isBanned(user) ? '解禁' : '封禁' }}</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 模型服务与系统 -->
      <div v-else-if="tab === 'system'" class="col" style="gap: 16px">
        <div class="grid grid-2" style="align-items: start">
          <div class="card card-pad">
            <div class="section-head"><h3><Icon name="sparkles" :size="16" /> 模型服务状态</h3><span class="chip" :class="system?.aiHealth?.status === 'UP' ? 'chip-success' : 'chip-danger'">{{ system?.aiHealth?.status || 'UNKNOWN' }}</span></div>
            <div class="kv-grid">
              <div><span>当前模型</span><b>{{ system?.aiHealth?.model || '—' }}</b></div>
              <div><span>向量索引</span><b>{{ system?.aiHealth?.vectorDb || '—' }}</b></div>
              <div><span>模型 Key</span><b>{{ system?.aiHealth?.llmConfigured ? '已配置' : '未配置' }}</b></div>
              <div><span>服务状态</span><b>{{ system?.aiHealth?.status === 'UP' ? '运行中' : '不可用' }}</b></div>
            </div>
            <div v-if="system?.aiModels?.models?.length" style="margin-top: 12px">
              <div class="small muted" style="margin-bottom: 6px">可选模型清单</div>
              <div class="row-wrap">
                <span v-for="model in system.aiModels.models" :key="model.id" class="chip" :class="model.id === system.aiModels.defaultModel ? 'chip-primary' : 'chip-muted'">{{ model.label || model.id }}</span>
              </div>
            </div>
          </div>
          <div class="card card-pad">
            <div class="section-head"><h3><Icon name="chart" :size="16" /> 运营数据总览</h3><span class="small muted">平台使用情况</span></div>
            <div class="grid grid-2 usage-grid">
              <div class="usage-box"><span>注册用户</span><b>{{ system?.usage?.users ?? 0 }}</b></div>
              <div class="usage-box"><span>课程资料</span><b>{{ system?.usage?.docs ?? 0 }}</b></div>
              <div class="usage-box"><span>累计提问</span><b>{{ system?.usage?.questions ?? 0 }}</b></div>
              <div class="usage-box"><span>学习记录</span><b>{{ system?.usage?.records ?? 0 }}</b></div>
            </div>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h3><Icon name="clock" :size="16" /> 最近检索请求日志</h3><span class="small muted">最近 {{ (system?.ragLogs || []).length }} 条</span></div>
          <div v-if="!(system?.ragLogs || []).length" class="empty" style="padding: 26px"><p>暂无请求日志。在智能问答中选中资料后提问，或发起检索调试，这里会出现耗时、命中数与置信度。</p></div>
          <div v-else class="table-wrap">
            <table class="data-table">
              <thead><tr><th>时间</th><th>类型</th><th>查询</th><th>资料</th><th>命中</th><th>置信 / 开关</th><th>耗时</th></tr></thead>
              <tbody>
                <tr v-for="(log, index) in system.ragLogs.slice(0, 20)" :key="index">
                  <td class="small muted" style="white-space: nowrap">{{ log.time }}</td>
                  <td><span class="chip" :class="log.kind === 'qa' ? 'chip-primary' : 'chip-purple'">{{ log.kind === 'qa' ? '资料增强' : '检索调试' }}</span></td>
                  <td><div class="log-query">{{ log.query }}</div></td>
                  <td class="small muted">{{ log.docs?.length || 0 }} 篇</td>
                  <td>{{ log.hits ?? 0 }}</td>
                  <td>
                    <template v-if="log.kind === 'qa'">
                      <span class="chip" :class="log.refused ? 'chip-danger' : (log.confidence >= 0.72 ? 'chip-success' : 'chip-warning')">{{ log.refused ? '拒答' : `${Math.round((log.confidence || 0) * 100)}%` }}</span>
                    </template>
                    <template v-else>
                      <span class="small muted">改写 {{ log.rewrite ? '开' : '关' }} · 重排 {{ log.rerank ? '开' : '关' }} · {{ log.chunkStrategy }}</span>
                    </template>
                  </td>
                  <td class="small muted">{{ ((log.costMs || 0) / 1000).toFixed(2) }} s</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="card">
          <div class="card-head"><h3><Icon name="clock" :size="16" /> 最近反馈动态</h3><span class="small muted">badcase 状态更新 / 最新反馈</span></div>
          <div v-if="!recentActivities.length" class="empty" style="padding: 24px"><p>暂无反馈动态。</p></div>
          <div v-else class="list">
            <div v-for="row in recentActivities" :key="`act-${row.id}`" class="list-item activity-row">
              <span class="chip" :class="STATUS_TONE[row.status] || 'chip-muted'">{{ STATUS_LABEL[row.status] || row.status }}</span>
              <div class="grow" style="min-width: 0">
                <div class="title">{{ row.reason || (row.rating === 'useful' ? '有用反馈' : '无用反馈') }}</div>
                <div class="desc">{{ row.question || '—' }}</div>
              </div>
              <span class="small muted">{{ formatDateTime(row.updateTime || row.createTime) }}</span>
            </div>
          </div>
        </div>
        <div class="answer-box" style="margin: 0">
          <div class="label">模型服务与日志说明</div>
          <div class="text">模型服务状态实时取自模型服务健康检查；检索请求日志记录查询摘要、命中数、置信度、耗时与开关状态，便于排查问题，不展示 API Key、密码或完整课程原文。日志在服务重启后会清空，反馈动态与处理记录会持久保存。</div>
        </div>
      </div>

      <AdminReportsView v-else-if="tab === 'reports'" />
      <AdminDocFeedbackView v-else />
    </template>

    <ModalDialog v-model:open="modalOpen" title="处理 badcase" width="560px">
      <div v-if="editTarget" class="col" style="gap: 12px">
        <div class="answer-box" style="margin-top: 0">
          <div class="label">原始问题</div>
          <div class="text">{{ editTarget.question || '—' }}</div>
        </div>
        <div class="field">
          <label>处理状态</label>
          <select v-model="editForm.status" class="select">
            <option v-for="(label, key) in STATUS_LABEL" :key="key" :value="key">{{ label }}</option>
          </select>
        </div>
        <div class="field">
          <label>管理员备注 / 失败原因标注</label>
          <textarea v-model="editForm.adminNote" class="textarea" rows="4" maxlength="1000" placeholder="如：召回失败（关键段落未被召回）、引用不实、答非所问、拒答错误……"></textarea>
        </div>
      </div>
      <template #footer>
        <button class="btn" @click="modalOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="updateBusy" @click="saveHandle">{{ updateBusy ? '保存中…' : '保存处理结果' }}</button>
      </template>
    </ModalDialog>

    <ModalDialog v-model:open="userEditOpen" title="编辑用户信息" width="560px">
      <div v-if="userEditTarget" class="col" style="gap: 12px">
        <div class="grid grid-2" style="gap: 12px">
          <label class="field">
            <span>用户名</span>
            <input class="input" :value="userEditTarget.username" disabled />
          </label>
          <label class="field">
            <span>昵称</span>
            <input v-model="userEditForm.nickname" class="input" maxlength="20" placeholder="昵称最多 20 字" />
          </label>
          <label class="field">
            <span>邮箱</span>
            <input v-model="userEditForm.email" class="input" maxlength="50" placeholder="name@example.com" />
          </label>
          <label class="field">
            <span>专业</span>
            <input v-model="userEditForm.major" class="input" maxlength="50" placeholder="如：计算机科学与技术" />
          </label>
          <label class="field">
            <span>年级</span>
            <input v-model="userEditForm.grade" class="input" maxlength="20" placeholder="如：2024 级" />
          </label>
          <label class="field">
            <span>账号状态</span>
            <select v-model="userEditForm.banned" class="select" :disabled="!canToggleBan(userEditTarget)">
              <option :value="false">正常</option>
              <option :value="true">已封禁（无法登录）</option>
            </select>
          </label>
        </div>
        <div class="small muted" style="line-height: 1.7">管理员账号不可封禁；封禁后该用户将无法登录，已登录会话会在下一次请求时失效。</div>
      </div>
      <template #footer>
        <button class="btn" @click="userEditOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="userEditSaving" @click="saveUserEdit">{{ userEditSaving ? '保存中…' : '保存修改' }}</button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.admin-hero { background: linear-gradient(135deg, #ffffff 0%, #f8f8ff 60%, #f4f6ff 100%); }
.hero-stats { margin-top: 13px; gap: 10px; }
.hero-stat { border: 1px solid var(--line); border-radius: 12px; padding: 11px 13px; background: #fff; display: flex; flex-direction: column; gap: 3px; }
.hero-stat span { font-size: 11.5px; color: var(--text-3); }
.hero-stat b { font-size: 24px; line-height: 1.1; color: var(--text-1); }
.hero-stat b small { font-size: 12px; color: var(--text-3); margin-left: 2px; }
.hero-stat em { font-style: normal; font-size: 10.8px; color: var(--text-3); }
.hero-stat.warning { border-color: #f3dfba; background: #fffdf7; }
.hero-stat.success { border-color: #cdeadd; background: #fbfffd; }
.tabs .tab { display: inline-flex; align-items: center; gap: 5px; }
.badcase-list { max-height: 700px; overflow: auto; }
.badcase-row { padding: 13px 16px; border-bottom: 1px solid var(--line); }
.badcase-row:last-child { border-bottom: 0; }
.badcase-head { display: flex; align-items: center; gap: 6px; margin-bottom: 7px; }
.badcase-question { font-size: 13.5px; font-weight: 700; color: var(--text-1); line-height: 1.6; }
.badcase-answer { margin-top: 5px; padding: 9px 11px; background: #fbfbfe; border: 1px solid #eef0f8; border-radius: 9px; font-size: 12.2px; line-height: 1.7; color: var(--text-2); white-space: pre-wrap; display: -webkit-box; -webkit-line-clamp: 4; -webkit-box-orient: vertical; overflow: hidden; }
.badcase-meta { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 8px; }
.reason-tag { display: inline-flex; align-items: center; gap: 4px; background: #fff4f2; color: #b44c38; border-radius: 6px; padding: 3px 7px; font-size: 11.5px; }
.correction-tag, .note-tag { background: #f5f6fc; color: var(--text-2); border-radius: 6px; padding: 3px 7px; font-size: 11.5px; line-height: 1.55; }
.note-tag { background: #f1faf5; color: #176b4a; }
.badcase-actions { margin-top: 9px; gap: 7px; }
.table-wrap { overflow-x: auto; }
.data-table { width: 100%; border-collapse: collapse; font-size: 12.3px; }
.data-table th { text-align: left; color: var(--text-3); font-size: 11px; font-weight: 700; padding: 9px 16px; background: #fbfbfe; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); white-space: nowrap; }
.data-table td { padding: 11px 16px; border-bottom: 1px solid var(--line); color: var(--text-2); vertical-align: middle; }
.data-table tr:last-child td { border-bottom: 0; }
.count-pill { font-family: Consolas, monospace; background: #f3f4fb; border-radius: 5px; padding: 1px 5px; }
.role-select { min-width: 170px; padding: 6px 8px; font-size: 12px; }
.section-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 13px; }
.section-head h3 { font-size: 15px; display: flex; align-items: center; gap: 7px; }
.kv-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
.kv-grid > div { border: 1px solid var(--line); border-radius: 9px; padding: 9px 11px; background: #fbfbfe; }
.kv-grid span { display: block; font-size: 11px; color: var(--text-3); margin-bottom: 3px; }
.kv-grid b { font-size: 13px; color: var(--text-2); }
.usage-grid { gap: 9px; }
.usage-box { border: 1px solid var(--line); border-radius: 10px; padding: 11px 12px; background: #fbfbfe; display: flex; flex-direction: column; gap: 3px; }
.usage-box span { font-size: 11px; color: var(--text-3); }
.usage-box b { font-size: 23px; color: var(--text-1); }
.activity-row { display: flex; align-items: center; gap: 10px; padding: 11px 16px; border-bottom: 1px solid var(--line); }
.activity-row:last-child { border-bottom: 0; }
.log-query { max-width: 330px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
@media (max-width: 900px) { .hero-stats { grid-template-columns: repeat(2, 1fr); } .kv-grid { grid-template-columns: 1fr; } }
</style>
