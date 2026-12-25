<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import MarkdownText from '../components/MarkdownText.vue'
import SourceList from '../components/SourceList.vue'
import SentenceTrace from '../components/SentenceTrace.vue'
import ModalDialog from '../components/ModalDialog.vue'
import { chatApi, docApi, feedbackApi } from '../api'
import { toast } from '../utils/toast'
import { relativeTime } from '../utils/format'

const route = useRoute()
const router = useRouter()

/* ---- 会话列表（B2 / B4 / B5） ---- */
const sessions = ref([])
const sessionsTotal = ref(0)
const sessionsLoading = ref(false)
const sessionsLoadedAll = ref(false)

/* ---- 消息（B1 / B3 / C5） ---- */
const activeSessionId = ref(null)
const activeTitle = ref('')
const messages = ref([])
const messagesLoading = ref(false)
const scrollEl = ref(null)

/* ---- 提问区 ---- */
const readyDocs = ref([])
const selectedDocIds = ref([])
const courseFilter = ref('')
const docKeyword = ref('')
const DOC_PANEL_KEY = 'studymate.chat.docPanelOpen'
const docPanelOpen = ref(localStorage.getItem(DOC_PANEL_KEY) !== '0')
const input = ref('')
const sending = ref(false)
const failedContent = ref('')
const copiedKey = ref('')
let copyTimer = null

/* ---- 模型选择（下拉列出可用模型；个性化配置在「模型设置」页维护） ---- */
const modelOptions = ref([])
const defaultModel = ref('')
const model = ref('')
let lastNotifiedModel = model.value
const modelLabel = computed(
  () => modelOptions.value.find((item) => item.id === model.value)?.label || model.value || '默认模型'
)
// 用户自己配置的模型可能不在建议清单里，补一项，避免下拉框显示空白
const modelChoices = computed(() => {
  const list = modelOptions.value.map((item) => ({ id: item.id, label: item.label || item.id }))
  if (model.value && !list.some((item) => item.id === model.value)) {
    list.unshift({ id: model.value, label: model.value })
  }
  return list
})

/* ---- 弹窗 ---- */
const renameOpen = ref(false)
const renameValue = ref('')
const renameSaving = ref(false)
const renameTarget = ref(null)
const deleteOpen = ref(false)
const deleteTarget = ref(null)
const deleteSaving = ref(false)

/* ---- RAG 结果反馈 ---- */
const feedbackOpen = ref(false)
const feedbackTarget = ref(null)
const feedbackReason = ref('')
const feedbackCorrection = ref('')
const feedbackSaving = ref(false)
const FEEDBACK_REASONS = ['资料未覆盖 / 召回失败', '引用不实', '答非所问', '拒答错误', '内容不准确', '其他']

/* ---- 提问模板 / 知识点联想 ---- */
const TEMPLATES = [
  { label: '概念解释', prefix: '请解释以下概念的含义、原理和关键要点：' },
  { label: '对比辨析', prefix: '请对比以下概念的异同，并说明各自适用场景：' },
  { label: '解题思路', prefix: '请给出以下问题的解题思路和步骤：' },
  { label: '复习提纲', prefix: '请为以下知识点整理一份复习提纲：' }
]

const docKnowledgePoints = computed(() => {
  const points = []
  for (const doc of readyDocs.value) {
    if (!selectedDocIds.value.length || selectedDocIds.value.includes(doc.docId)) {
      for (const point of doc.knowledgePoints || []) {
        if (!points.some((item) => item.name === point)) points.push({ name: point, docId: doc.docId })
      }
    }
  }
  return points.slice(0, 14)
})

const courseOptions = computed(() => [...new Set(readyDocs.value.map((doc) => doc.course).filter(Boolean))])
const visibleReadyDocs = computed(() => {
  const keyword = docKeyword.value.trim().toLowerCase()
  return [...readyDocs.value]
    .filter((doc) => !courseFilter.value || doc.course === courseFilter.value)
    .filter((doc) => {
      if (!keyword) return true
      const text = [
        doc.fileName,
        doc.course,
        doc.chapter,
        doc.shared ? '共享资料' : '个人资料',
        ...(doc.knowledgePoints || [])
      ].filter(Boolean).join(' ').toLowerCase()
      return text.includes(keyword)
    })
    .sort((a, b) => `${a.course || ''}${a.chapter || ''}${a.fileName || ''}`.localeCompare(`${b.course || ''}${b.chapter || ''}${b.fileName || ''}`, 'zh-CN'))
})

const SUGGESTS = [
  '什么是 TCP 三次握手？',
  '用一个生活例子解释进程与线程的区别',
  '帮我梳理计算机网络的分层结构',
  '数据库索引为什么能加快查询？'
]

const canSend = computed(() => input.value.trim().length > 0 && !sending.value)

async function loadSessions(reset = false) {
  if (reset) sessionsLoadedAll.value = false
  if (sessionsLoadedAll.value && !reset) return
  sessionsLoading.value = true
  try {
    const page = reset ? 1 : Math.floor(sessions.value.length / 20) + 1
    const data = await chatApi.sessions({ page, pageSize: 20 })
    const records = data?.records || []
    sessions.value = reset ? records : [...sessions.value, ...records]
    sessionsTotal.value = data?.total || 0
    sessionsLoadedAll.value = sessions.value.length >= sessionsTotal.value
  } finally {
    sessionsLoading.value = false
  }
}

async function loadReadyDocs() {
  try {
    const data = await docApi.list({ page: 1, pageSize: 50, scope: 'all' })
    readyDocs.value = (data?.records || []).filter((item) => item.status === 'READY')
  } catch {
    readyDocs.value = []
  }
}

async function loadModels() {
  try {
    const data = await chatApi.models()
    modelOptions.value = data?.models || []
    defaultModel.value = data?.defaultModel || ''
    // 默认模型由后端决定：设置页配过就是自己的模型，否则是 .env 的默认模型
    model.value = defaultModel.value || modelOptions.value[0]?.id || ''
    lastNotifiedModel = model.value
  } catch {
    modelOptions.value = []
  }
}

function onModelChange() {
  const next = String(model.value || '').trim() || defaultModel.value
  model.value = next
  if (next && next !== lastNotifiedModel) {
    lastNotifiedModel = next
    toast.success(`已切换模型：${modelLabel.value}`)
  }
}

function applyTemplate(template) {
  input.value = `${template.prefix}${input.value.trim()}`
  nextTick(() => {
    const textarea = document.querySelector('.composer-box textarea')
    textarea?.focus()
  })
}

function useKnowledgePoint(point, docId) {
  input.value = `请解释“${point}”的含义、原理和关键要点。`
  if (docId && !selectedDocIds.value.includes(docId) && selectedDocIds.value.length < 5) {
    selectedDocIds.value.push(docId)
  }
  nextTick(() => document.querySelector('.composer-box textarea')?.focus())
}

function confidenceLabel(message) {
  if (message.confidenceLabel) {
    return { high: '高置信', medium: '中置信', low: '低置信' }[message.confidenceLabel] || message.confidenceLabel
  }
  const value = Number(message.confidence)
  if (!Number.isFinite(value)) return ''
  if (message.refused || value < 0.45) return '低置信'
  return value >= 0.72 ? '高置信' : '中置信'
}

function confidenceTone(message) {
  if (message.refused || message.confidence < 0.45) return 'low'
  return message.confidence >= 0.72 ? 'high' : 'medium'
}

async function submitFeedback(payload) {
  const target = feedbackTarget.value
  if (!target) return
  feedbackSaving.value = true
  try {
    const data = await feedbackApi.submit({
      messageId: target.messageId,
      rating: payload.rating,
      reason: payload.reason || undefined,
      correction: payload.correction || undefined
    })
    target.feedback = data
    feedbackOpen.value = false
    toast.success(payload.rating === 'useful' ? '感谢反馈，已标记为有用' : '反馈已提交，将进入 badcase 池用于改进')
  } catch {
    /* 已统一提示 */
  } finally {
    feedbackSaving.value = false
  }
}

function clickFeedback(message, rating) {
  if (message.role !== 'assistant' || typeof message.messageId !== 'number') return
  if (rating === 'useful') {
    feedbackTarget.value = message
    submitFeedback({ rating })
    return
  }
  feedbackTarget.value = message
  feedbackReason.value = message.feedback?.reason || ''
  feedbackCorrection.value = message.feedback?.correction || ''
  feedbackOpen.value = true
}

function submitUselessFeedback() {
  if (!feedbackReason.value) {
    toast.info('请选择反馈原因')
    return
  }
  submitFeedback({
    rating: 'useless',
    reason: feedbackReason.value,
    correction: feedbackCorrection.value.trim() || undefined
  })
}
async function openSession(sessionId) {
  if (activeSessionId.value === sessionId && messages.value.length) return
  messagesLoading.value = true
  failedContent.value = ''
  try {
    const loaded = await chatApi.messages(sessionId)
    messages.value = loaded.map((item) => ({ ...item, activeCite: -1 }))
    activeSessionId.value = sessionId
    activeTitle.value = sessions.value.find((item) => item.sessionId === sessionId)?.title || '历史会话'
    scrollToBottom()
  } catch {
    /* 已统一提示 */
  } finally {
    messagesLoading.value = false
  }
}

function newChat() {
  activeSessionId.value = null
  activeTitle.value = ''
  messages.value = []
  failedContent.value = ''
  toast.info('已开启新对话')
}

function toggleDoc(docId) {
  const index = selectedDocIds.value.indexOf(docId)
  if (index > -1) {
    selectedDocIds.value.splice(index, 1)
    return
  }
  if (selectedDocIds.value.length >= 5) {
    toast.error('最多选择 5 个资料')
    return
  }
  selectedDocIds.value.push(docId)
}

function clearSelectedDocs() {
  selectedDocIds.value = []
}

function setDocPanelOpen(open) {
  docPanelOpen.value = open
  try {
    localStorage.setItem(DOC_PANEL_KEY, open ? '1' : '0')
  } catch {
    /* localStorage 不可用时仅保留当前会话内的展开状态 */
  }
}

function toggleDocPanel() {
  setDocPanelOpen(!docPanelOpen.value)
}

function buildLocalMessage(content) {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return {
    messageId: `local-${now.getTime()}`,
    role: 'user',
    content,
    createTime: `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
  }
}

async function writeClipboard(text) {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text)
      return true
    } catch {
      /* 非安全上下文或浏览器权限受限时，使用下面的兼容方案 */
    }
  }
  const area = document.createElement('textarea')
  area.value = text
  area.setAttribute('readonly', '')
  area.style.position = 'fixed'
  area.style.left = '-9999px'
  area.style.opacity = '0'
  document.body.appendChild(area)
  area.select()
  let ok = false
  try {
    ok = document.execCommand('copy')
  } catch {
    ok = false
  }
  document.body.removeChild(area)
  return ok
}

async function copyMessage(message) {
  if (!message?.content || message.pending) return
  const ok = await writeClipboard(String(message.content))
  if (!ok) {
    toast.error('复制失败，请手动选中文本复制')
    return
  }
  const key = String(message.messageId)
  copiedKey.value = key
  if (copyTimer) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    if (copiedKey.value === key) copiedKey.value = ''
  }, 1800)
  toast.success(message.role === 'user' ? '已复制提问' : '已复制回答')
}

async function sendMessage(preset) {
  const content = String(preset ?? input.value).trim()
  if (!content || sending.value) return
  if (content.length > 2000) {
    toast.error('问题最多 2000 字')
    return
  }
  const userMessage = buildLocalMessage(content)
  const placeholder = { messageId: `pending-${Date.now()}`, role: 'assistant', pending: true, model: model.value || null }
  messages.value.push(userMessage, placeholder)
  input.value = ''
  failedContent.value = ''
  sending.value = true
  scrollToBottom()

  try {
    // 统一问答：未选资料走通用智能问答；选了资料自动走 RAG 资料增强链路。
    const data = await chatApi.send({
      sessionId: activeSessionId.value,
      content,
      model: model.value || undefined,
      docIds: selectedDocIds.value.length ? [...selectedDocIds.value] : undefined
    })

    const index = messages.value.indexOf(placeholder)
    const answerMessage = {
      messageId: data.messageId,
      role: 'assistant',
      content: data.answer,
      sources: data.sources || null,
      knowledgePoints: data.knowledgePoints || null,
      model: data.model || model.value || null,
      confidence: data.confidence ?? null,
      confidenceLabel: data.confidenceLabel || null,
      refused: Boolean(data.refused),
      citationCoverage: data.citationCoverage ?? null,
      queryAnalysis: data.queryAnalysis || null,
      feedback: null,
      activeCite: -1,
      createTime: data.createTime
    }
    if (index > -1) messages.value.splice(index, 1, answerMessage)
    else messages.value.push(answerMessage)

    const isNewSession = !activeSessionId.value
    activeSessionId.value = data.sessionId
    if (isNewSession) {
      activeTitle.value = content.slice(0, 20)
      await loadSessions(true)
    } else {
      await loadSessions(true)
    }
  } catch (error) {
    const index = messages.value.indexOf(placeholder)
    if (index > -1) messages.value.splice(index, 1)
    const userIndex = messages.value.indexOf(userMessage)
    if (userIndex > -1) messages.value.splice(userIndex, 1)
    input.value = content
    failedContent.value = error?.message || '发送失败，请重试'
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

function scrollToBottom() {
  nextTick(() => {
    const element = scrollEl.value
    if (element) element.scrollTop = element.scrollHeight
  })
}

function autoGrow(event) {
  const element = event.target
  element.style.height = 'auto'
  element.style.height = `${Math.min(element.scrollHeight, 160)}px`
}

function onEnter(event) {
  if (event.shiftKey) return
  event.preventDefault()
  sendMessage()
}

function openRename(session) {
  renameTarget.value = session
  renameValue.value = session.title
  renameOpen.value = true
}

async function confirmRename() {
  const title = renameValue.value.trim()
  if (!title || title.length > 50) {
    toast.error('标题需为 1~50 字')
    return
  }
  renameSaving.value = true
  try {
    await chatApi.renameSession(renameTarget.value.sessionId, title)
    renameTarget.value.title = title
    if (activeSessionId.value === renameTarget.value.sessionId) activeTitle.value = title
    toast.success('会话已重命名')
    renameOpen.value = false
  } catch {
    /* 已统一提示 */
  } finally {
    renameSaving.value = false
  }
}

function openDelete(session) {
  deleteTarget.value = session
  deleteOpen.value = true
}

async function confirmDelete() {
  deleteSaving.value = true
  const target = deleteTarget.value
  try {
    await chatApi.removeSession(target.sessionId)
    sessions.value = sessions.value.filter((item) => item.sessionId !== target.sessionId)
    sessionsTotal.value = Math.max(0, sessionsTotal.value - 1)
    if (activeSessionId.value === target.sessionId) {
      activeSessionId.value = null
      activeTitle.value = ''
      messages.value = []
    }
    toast.success('会话已删除')
    deleteOpen.value = false
  } catch {
    /* 已统一提示 */
  } finally {
    deleteSaving.value = false
  }
}

async function applyRouteQuery() {
  if (typeof route.query.docs === 'string' && route.query.docs) {
    selectedDocIds.value = route.query.docs
      .split(',')
      .map((item) => Number(item))
      .filter((item) => Number.isFinite(item) && item > 0)
      .slice(0, 5)
    if (selectedDocIds.value.length) setDocPanelOpen(true)
  }
  if (route.query.session) {
    await openSession(Number(route.query.session))
  } else if (route.query.sessionId) {
    await openSession(Number(route.query.sessionId))
  }
}

onMounted(async () => {
  await Promise.all([loadSessions(true), loadReadyDocs(), loadModels()])
  await applyRouteQuery()
})

onBeforeUnmount(() => {
  if (copyTimer) window.clearTimeout(copyTimer)
})
</script>

<template>
  <div class="chat-layout">
    <!-- 会话列表 -->
    <aside class="card chat-side">
      <div class="card-head" style="padding: 13px 16px">
        <h3><Icon name="chat" :size="16" /> 对话历史</h3>
        <button class="btn btn-sm btn-primary" @click="newChat"><Icon name="plus" :size="14" /> 新对话</button>
      </div>
      <div class="chat-side-list">
        <div v-if="sessionsLoading && !sessions.length" class="loading-block"><span class="spinner"></span></div>
        <div v-else-if="!sessions.length" class="empty" style="padding: 30px 12px">
          <div class="empty-icon" style="width: 44px; height: 44px"><Icon name="chat" :size="20" /></div>
          <p>还没有历史会话，右侧直接提问试试吧</p>
        </div>
        <div
          v-for="session in sessions"
          :key="session.sessionId"
          class="session-item"
          :class="{ active: activeSessionId === session.sessionId }"
          @click="openSession(session.sessionId)"
        >
          <div class="s-title">{{ session.title }}</div>
          <div class="s-meta">
            <span>{{ session.messageCount }} 条</span>
            <span>{{ relativeTime(session.updateTime || session.createTime) }}</span>
          </div>
          <div class="s-actions">
            <button class="icon-btn" title="重命名" @click.stop="openRename(session)"><Icon name="edit" :size="13" /></button>
            <button class="icon-btn" title="删除" @click.stop="openDelete(session)"><Icon name="trash" :size="13" /></button>
          </div>
        </div>
        <div v-if="!sessionsLoadedAll && sessions.length" style="padding: 10px">
          <button class="btn btn-sm btn-block" :disabled="sessionsLoading" @click="loadSessions(false)">
            {{ sessionsLoading ? '加载中…' : `加载更多（共 ${sessionsTotal} 个会话）` }}
          </button>
        </div>
      </div>
    </aside>

    <!-- 对话主区 -->
    <section class="card chat-main">
      <div class="chat-head">
        <div class="row" style="gap: 8px; min-width: 0">
          <span class="chip chip-primary">
            <Icon name="chat" :size="13" />
            智能问答
          </span>
          <span v-if="selectedDocIds.length" class="chip chip-purple">
            <Icon name="doc" :size="13" />
            资料增强 · {{ selectedDocIds.length }} 篇
          </span>
          <span style="font-weight: 650; font-size: 14px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap">
            {{ activeSessionId ? activeTitle || '历史会话' : '新对话' }}
          </span>
        </div>
        <div class="row" style="gap: 8px">
          <span v-if="model" class="chip chip-muted" :title="`当前使用的模型：${modelLabel}`">
            <Icon name="sparkles" :size="12" />
            {{ model }}
          </span>
          <button class="btn btn-sm" :disabled="messagesLoading" @click="activeSessionId && openSession(activeSessionId)">
            <Icon name="refresh" :size="14" /> 刷新
          </button>
        </div>
      </div>

      <div ref="scrollEl" class="chat-scroll">
        <div v-if="messagesLoading" class="loading-block"><span class="spinner"></span> 加载消息中…</div>

        <div v-else-if="!messages.length" class="chat-empty">
          <div class="empty-icon" style="width: 62px; height: 62px; border-radius: 20px">
            <Icon name="sparkles" :size="30" />
          </div>
          <div class="big">有什么学习问题，尽管问我</div>
          <p class="muted small" style="max-width: 460px; line-height: 1.8">
            直接提问，也可以选择个人或默认资料库中的资料来增强回答：选中资料后会基于资料作答，并附带原文引用与来源卡片。
          </p>
          <div class="suggest-row">
            <button v-for="item in SUGGESTS" :key="item" class="suggest" @click="sendMessage(item)">{{ item }}</button>
          </div>
          <div class="template-row">
            <span class="muted small">提问模板</span>
            <button v-for="item in TEMPLATES" :key="item.label" class="template-chip" @click="applyTemplate(item)">
              {{ item.label }}
            </button>
          </div>
        </div>

        <div v-for="message in messages" :key="message.messageId" class="msg" :class="message.role === 'user' ? 'msg-user' : 'msg-assistant'">
          <div class="who">{{ message.role === 'user' ? '我' : 'AI' }}</div>
          <div class="bubble-wrap">
            <div class="bubble">
              <div v-if="message.pending" class="typing"><i></i><i></i><i></i></div>
              <template v-else-if="message.role === 'user'">{{ message.content }}</template>
              <template v-else>
                <details v-if="message.queryAnalysis?.rewrittenQuery" class="query-box">
                  <summary>查询理解 · {{ message.queryAnalysis.intent || '事实查询' }}</summary>
                  <div class="query-line"><b>改写查询：</b>{{ message.queryAnalysis.rewrittenQuery }}</div>
                  <div v-if="message.queryAnalysis.keywords?.length" class="query-line">
                    <b>关键词：</b>{{ message.queryAnalysis.keywords.join('、') }}
                  </div>
                </details>
                <MarkdownText :text="message.content" />
                <SourceList
                  :sources="message.refused ? [] : message.sources || []"
                  :active-index="message.activeCite ?? -1"
                  @select="message.activeCite = $event"
                />
                <SentenceTrace
                  v-if="!message.refused && message.sources?.length"
                  :content="message.content"
                  :sources="message.sources"
                  :active-index="message.activeCite ?? -1"
                  @select="message.activeCite = $event"
                />
                <div v-if="!message.refused && message.sources?.length" class="ai-disclaimer">
                  <Icon name="info" :size="12" />
                  AI 基于所选资料生成，仅供学习参考；请以教材与教师讲解为准。
                </div>
                <div v-if="typeof message.messageId === 'number'" class="feedback-row">
                  <span class="muted">这条回答有帮助吗？</span>
                  <button
                    class="feedback-btn"
                    :class="{ on: message.feedback?.rating === 'useful' }"
                    title="有用"
                    @click="clickFeedback(message, 'useful')"
                  >
                    <Icon name="thumbUp" :size="13" /> 有用
                  </button>
                  <button
                    class="feedback-btn"
                    :class="{ on: message.feedback?.rating === 'useless' }"
                    title="无用 / 引用有误"
                    @click="clickFeedback(message, 'useless')"
                  >
                    <Icon name="thumbDown" :size="13" /> 无用 / 纠错
                  </button>
                  <span v-if="message.feedback" class="feedback-state">
                    已反馈{{ message.feedback.status && message.feedback.status !== 'OPEN' ? ' · 已处理' : '' }}
                  </span>
                </div>
              </template>
            </div>
            <div v-if="!message.pending && message.content" class="copy-row">
              <button
                class="copy-btn"
                :class="{ copied: copiedKey === String(message.messageId) }"
                :title="message.role === 'user' ? '复制本次提问' : '复制本次回答'"
                @click="copyMessage(message)"
              >
                <Icon :name="copiedKey === String(message.messageId) ? 'check' : 'copy'" :size="13" />
                {{ copiedKey === String(message.messageId) ? '已复制' : (message.role === 'user' ? '复制提问' : '复制回答') }}
              </button>
            </div>
            <div class="msg-meta">
              <span
                v-if="message.role === 'assistant' && message.confidence != null"
                class="chip confidence-chip"
                :class="confidenceTone(message)"
                :title="message.citationCoverage != null ? `句子引用覆盖率 ${Math.round(message.citationCoverage * 100)}%` : '依据检索得分与引用覆盖估算'"
              >
                {{ Math.round(message.confidence * 100) }}% · {{ confidenceLabel(message) }}
              </span>
              <span v-if="message.role === 'assistant' && message.refused" class="chip refused-chip">资料不足 · 已拒答</span>
              <span v-if="message.role === 'assistant' && message.model" class="chip chip-muted" :title="`由 ${message.model} 生成`">
                <Icon name="sparkles" :size="11" />
                {{ message.model }}
              </span>
              <span v-if="message.role === 'assistant' && message.knowledgePoints?.length">
                <span v-for="point in message.knowledgePoints" :key="point" class="chip chip-primary" style="margin-right: 4px">{{ point }}</span>
              </span>
              <span v-if="message.createTime" class="muted">{{ message.createTime }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="composer">
        <div v-if="failedContent" class="row" style="margin-bottom: 10px; color: var(--danger); font-size: 12.5px">
          <Icon name="alert" :size="14" />
          <span>{{ failedContent }}</span>
        </div>
        <div class="composer-box">
          <textarea
            v-model="input"
            rows="1"
            placeholder="输入你的问题，Enter 发送，Shift + Enter 换行（最多 2000 字）；在下方选择资料可增强回答"
            @input="autoGrow"
            @keydown.enter="onEnter"
          ></textarea>
          <div class="composer-bar">
            <div class="row" style="gap: 8px; flex-wrap: wrap">
              <label class="model-picker" :title="`当前模型：${modelLabel}（在「模型设置」页可以改默认模型与 API）`">
                <Icon name="sparkles" :size="13" />
                <select v-model="model" class="select model-select" @change="onModelChange">
                  <option v-if="!modelChoices.length" value="">（未获取到模型清单）</option>
                  <option v-for="item in modelChoices" :key="item.id" :value="item.id">{{ item.label }}</option>
                </select>
              </label>
              <span class="hint" v-if="selectedDocIds.length">已选 {{ selectedDocIds.length }} / 5 篇资料 · 回答将附引用</span>
              <span class="hint" v-else>未选资料 · 直接使用通用智能问答</span>
            </div>
            <button class="btn btn-primary" :disabled="!canSend" @click="sendMessage()">
              <span v-if="sending" class="spinner light"></span>
              <Icon v-else name="send" :size="15" />
              {{ sending ? '思考中…' : '发送' }}
            </button>
          </div>
        </div>

        <div class="doc-attach">
          <div class="doc-attach-head">
            <div class="row" style="gap: 6px; min-width: 0">
              <Icon name="book" :size="15" />
              <b>可用资料</b>
              <span v-if="selectedDocIds.length" class="small muted">已选 {{ selectedDocIds.length }} / 5 篇</span>
            </div>
            <div class="row" style="gap: 6px">
              <button v-if="selectedDocIds.length" class="btn btn-sm" @click="clearSelectedDocs">
                <Icon name="close" :size="13" /> 清空已选
              </button>
              <button class="btn btn-sm" :aria-expanded="docPanelOpen" aria-controls="chat-doc-panel" @click="toggleDocPanel">
                <Icon :name="docPanelOpen ? 'chevronUp' : 'chevronDown'" :size="14" />
                {{ docPanelOpen ? '收起' : '展开' }}
              </button>
            </div>
          </div>

          <div v-show="docPanelOpen" id="chat-doc-panel" class="doc-attach-body">
          <div v-if="!readyDocs.length" class="row small muted doc-empty-row" style="gap: 8px">
            <Icon name="info" :size="14" />
            还没有可用于问答的资料，请先到
            <router-link :to="{ name: 'docs' }">我的资料库</router-link>
            上传 PDF / Word 并等待解析完成。
          </div>
          <template v-else>
            <div class="doc-search-row">
              <input
                v-model="docKeyword"
                type="search"
                class="input doc-search-input"
                placeholder="搜索资料名称、课程、章节或知识点"
              />
              <select v-if="courseOptions.length" v-model="courseFilter" class="select doc-course-select">
                <option value="">全部课程</option>
                <option v-for="course in courseOptions" :key="course" :value="course">{{ course }}</option>
              </select>
              <span class="small muted doc-count">{{ visibleReadyDocs.length }} / {{ readyDocs.length }} 篇</span>
            </div>
            <div v-if="visibleReadyDocs.length" class="doc-picker doc-picker-search">
              <button
                v-for="doc in visibleReadyDocs"
                :key="doc.docId"
                class="doc-pill"
                :class="{ on: selectedDocIds.includes(doc.docId) }"
                :title="`${doc.fileName}（${doc.shared ? '共享资料' : '个人资料'} · ${doc.course || '未分类'} · ${doc.chapter || '未分章'}）`"
                @click="toggleDoc(doc.docId)"
              >
                <Icon :name="selectedDocIds.includes(doc.docId) ? 'check' : 'doc'" :size="13" />
                <span v-if="doc.shared" class="doc-shared-tag">共享</span>
                <span>{{ doc.fileName }}</span>
              </button>
            </div>
            <div v-else class="doc-no-match small muted">没有匹配的资料，请尝试更换关键词或课程筛选。</div>
          </template>
          <div v-if="docKnowledgePoints.length" class="kp-suggest-row">
            <span class="muted small">知识点联想</span>
            <button
              v-for="item in docKnowledgePoints"
              :key="`${item.docId}-${item.name}`"
              class="kp-suggest"
              @click="useKnowledgePoint(item.name, item.docId)"
            >{{ item.name }}</button>
          </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 重命名弹窗 -->
    <ModalDialog v-model:open="renameOpen" title="重命名会话" width="420px">
      <div class="field">
        <label>会话标题（1~50 字）</label>
        <input v-model="renameValue" class="input" maxlength="50" @keydown.enter="confirmRename" />
      </div>
      <template #footer>
        <button class="btn" @click="renameOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="renameSaving" @click="confirmRename">
          {{ renameSaving ? '保存中…' : '保存' }}
        </button>
      </template>
    </ModalDialog>

    <!-- 删除弹窗 -->
    <ModalDialog v-model:open="deleteOpen" title="删除会话" width="420px">
      <p style="line-height: 1.8">
        确定删除会话「<b>{{ deleteTarget?.title }}</b>」吗？该会话的全部消息将一并删除，且无法恢复。
      </p>
      <template #footer>
        <button class="btn" @click="deleteOpen = false">取消</button>
        <button class="btn btn-danger" :disabled="deleteSaving" @click="confirmDelete">
          {{ deleteSaving ? '删除中…' : '确认删除' }}
        </button>
      </template>
    </ModalDialog>

    <!-- 结果反馈 / 引用纠错 -->
    <ModalDialog v-model:open="feedbackOpen" title="反馈问题与引用纠错" width="520px">
      <div class="col" style="gap: 13px">
        <div class="small muted" style="line-height: 1.7">
          该反馈会自动进入 badcase 池，管理员可标注原因、修正引用，并回流到评测集。
        </div>
        <div class="field">
          <label>主要问题 <span style="color: var(--danger)">*</span></label>
          <div class="reason-grid">
            <button
              v-for="reason in FEEDBACK_REASONS"
              :key="reason"
              type="button"
              class="reason-option"
              :class="{ on: feedbackReason === reason }"
              @click="feedbackReason = reason"
            >{{ reason }}</button>
          </div>
        </div>
        <div class="field">
          <label>引用纠错 / 补充说明（可选）</label>
          <textarea
            v-model="feedbackCorrection"
            class="textarea"
            rows="3"
            maxlength="1000"
            placeholder="例如：第 2 条引用与原文不符，实际应为……"
          ></textarea>
        </div>
      </div>
      <template #footer>
        <button class="btn" @click="feedbackOpen = false">取消</button>
        <button class="btn btn-primary" :disabled="feedbackSaving || !feedbackReason" @click="submitUselessFeedback">
          {{ feedbackSaving ? '提交中…' : '提交反馈' }}
        </button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.chat-layout { height: 100%; }

/* 模型下拉框：做成紧凑的胶囊，放在提问栏里不抢主按钮的视觉重量 */
.model-picker {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #fbfbfe;
  color: var(--primary-600);
  transition: all 0.16s ease;
}
.model-picker:focus-within {
  border-color: #b9bdf5;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12);
}
.model-picker .model-select {
  width: auto;
  max-width: 240px;
  padding: 3px 2px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-2);
  cursor: pointer;
  text-overflow: ellipsis;
}
.model-picker .model-select:focus {
  background: transparent;
  box-shadow: none;
}
.msg-meta .chip { font-size: 11px; padding: 2px 8px; }
.copy-row { display: flex; margin-top: 7px; }
.msg-user .copy-row { justify-content: flex-end; }
.copy-btn { display: inline-flex; align-items: center; gap: 5px; padding: 4px 10px; border: 1px solid var(--line); border-radius: 999px; background: #fff; color: var(--text-2); font-size: 11.5px; cursor: pointer; transition: all .15s ease; }
.copy-btn:hover { border-color: #b7bdf5; color: var(--primary-600); background: #f7f7ff; }
.copy-btn.copied { border-color: #a7dfc3; color: #14724b; background: #f0fbf5; font-weight: 700; }
.query-box { margin-bottom: 9px; padding: 7px 9px; border: 1px dashed #d9daf2; border-radius: 9px; background: #fafaff; font-size: 11.8px; color: var(--text-2); }
.query-box summary { cursor: pointer; color: var(--primary-600); font-weight: 650; user-select: none; }
.query-line { margin-top: 6px; line-height: 1.65; word-break: break-word; }
.ai-disclaimer { display: flex; align-items: flex-start; gap: 5px; margin-top: 8px; color: var(--text-3); font-size: 11px; line-height: 1.55; }
.feedback-row { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-top: 11px; padding-top: 9px; border-top: 1px dashed #e9e9f5; font-size: 11.5px; }
.feedback-btn { display: inline-flex; align-items: center; gap: 4px; padding: 4px 9px; border: 1px solid var(--line); border-radius: 999px; background: #fff; color: var(--text-2); font-size: 11.5px; cursor: pointer; transition: all .15s ease; }
.feedback-btn:hover { border-color: #b7bdf5; color: var(--primary-600); background: #f7f7ff; }
.feedback-btn.on { border-color: #9aa5f7; background: #eef2ff; color: var(--primary-600); font-weight: 700; }
.feedback-state { color: var(--text-3); font-size: 11px; }
.confidence-chip { font-size: 11px; padding: 2px 8px; }
.confidence-chip.high { background: #e9f8f0; color: #13724c; }
.confidence-chip.medium { background: #fff6e4; color: #9a6409; }
.confidence-chip.low { background: #fff0f0; color: #b94242; }
.refused-chip { font-size: 11px; padding: 2px 8px; background: #fff0f0; color: #b94242; }
.template-row, .kp-suggest-row { display: flex; align-items: center; justify-content: center; gap: 6px; flex-wrap: wrap; margin-top: 12px; }
.kp-suggest-row { justify-content: flex-start; margin-top: 10px; }
.template-chip, .kp-suggest { border: 1px solid #dfe1f5; background: #fbfbff; color: var(--primary-600); border-radius: 999px; padding: 3px 10px; font-size: 11.5px; cursor: pointer; }
.template-chip:hover, .kp-suggest:hover { background: #eef2ff; border-color: #b7bdf5; }
.kp-suggest { background: #fff; color: var(--text-2); border-color: var(--line); }
.reason-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 7px; }
.reason-option { text-align: left; padding: 8px 10px; border: 1px solid var(--line); border-radius: 9px; background: #fff; color: var(--text-2); font-size: 12px; cursor: pointer; }
.reason-option:hover { border-color: #b7bdf5; }
.reason-option.on { border-color: #8b96f3; background: #eef2ff; color: var(--primary-600); font-weight: 650; }
.course-nav { margin-top: 7px; flex-wrap: wrap; gap: 6px; }
.course-nav .select { width: auto; max-width: 220px; padding: 4px 8px; font-size: 12px; }
.doc-attach { margin-top: 10px; padding: 10px 12px; border: 1px solid #e5e8f6; border-radius: 12px; background: #fbfbff; }
.doc-attach-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; font-size: 12.5px; color: var(--text-2); }
.doc-attach-body { margin-top: 8px; }
.doc-attach-head b { font-size: 12.5px; color: var(--text-1); }
.doc-search-row { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-bottom: 7px; }
.doc-search-input { flex: 1 1 260px; min-width: 180px; padding: 6px 10px; font-size: 12px; border-radius: 9px; }
.doc-course-select { width: auto; max-width: 210px; padding: 5px 8px; font-size: 12px; }
.doc-count { white-space: nowrap; }
.doc-picker-search { max-height: 128px; overflow-y: auto; padding: 1px 2px 2px; }
.doc-no-match { padding: 6px 2px 2px; }
.doc-empty-row { margin-top: 4px; }
.doc-shared-tag { flex: none; padding: 1px 5px; border-radius: 5px; background: #e7f7ef; color: #14724b; font-size: 10px; font-weight: 700; }
@media (max-width: 640px) { .reason-grid { grid-template-columns: 1fr; } }
</style>
