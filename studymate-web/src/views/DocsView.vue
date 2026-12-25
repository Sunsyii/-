<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import EmptyState from '../components/EmptyState.vue'
import PagerBar from '../components/PagerBar.vue'
import ModalDialog from '../components/ModalDialog.vue'
import ChunkPreviewPanel from '../components/ChunkPreviewPanel.vue'
import DocFeedbackModal from '../components/DocFeedbackModal.vue'
import { docApi, favoriteApi } from '../api'
import { auth } from '../store/auth'
import { toast } from '../utils/toast'
import { docStatus, formatDateTime, formatFileSize } from '../utils/format'

const props = defineProps({
  adminMode: { type: Boolean, default: false }
})

const router = useRouter()
const route = useRoute()

const scope = ref(props.adminMode ? 'shared' : 'personal')
const isAdmin = computed(() => auth.user?.role === 'ADMIN')
const scopeTitle = computed(() => scope.value === 'shared' ? '共享资料库（默认）' : '我的资料')
const canUpload = computed(() => props.adminMode || scope.value === 'personal')
const uploadTargetLabel = computed(() => scope.value === 'shared' ? '共享资料库（所有用户可见）' : '我的资料（仅自己可见）')

const docs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const loading = ref(false)
const statusFilter = ref('ALL')
const selectedIds = ref([])

const uploading = ref(false)
const uploadPercent = ref(0)
const dragOver = ref(false)
const fileInput = ref(null)
const uploadCourse = ref('')
const uploadChapter = ref('')
const uploadVersion = ref('1.0')

const detailOpen = ref(false)
const detail = ref(null)
const detailManageable = computed(() => canManageDoc(detail.value))
const detailLoading = ref(false)
const metaForm = ref({ course: '', chapter: '', version: '1.0' })
const metaSaving = ref(false)
const chunkPreview = ref(false)
const reindexing = ref(false)
const retrying = ref(false)
const favoriteBusy = ref(null)
const docFeedbackOpen = ref(false)
const docFeedbackTarget = ref(null)

const confirmOpen = ref(false)
const confirmTarget = ref(null)
const confirming = ref(false)

const pollers = new Map()
const ACCEPT = ['pdf', 'doc', 'docx']
const MAX_SIZE = 20 * 1024 * 1024
const MAX_POLL = 60

const filteredDocs = computed(() =>
  statusFilter.value === 'ALL' ? docs.value : docs.value.filter((item) => item.status === statusFilter.value)
)

function canManageDoc(doc) {
  if (!doc?.editable) return false
  return props.adminMode ? true : !doc.shared
}

function extOf(name) {
  const index = String(name).lastIndexOf('.')
  return index > -1 ? String(name).slice(index + 1).toLowerCase() : ''
}

async function loadDocs() {
  loading.value = true
  try {
    const data = await docApi.list({ page: page.value, pageSize, scope: scope.value })
    docs.value = data?.records || []
    total.value = data?.total || 0
    selectedIds.value = selectedIds.value.filter((id) => docs.value.some((item) => item.docId === id && item.status === 'READY'))
  } finally {
    loading.value = false
  }
}

function pickFile() {
  fileInput.value?.click()
}

function onFileChange(event) {
  const files = [...(event.target.files || [])]
  if (files.length) handleFiles(files)
  event.target.value = ''
}

function onDrop(event) {
  dragOver.value = false
  const files = [...(event.dataTransfer?.files || [])]
  if (files.length) handleFiles(files)
}

async function handleFiles(files) {
  const targetScope = props.adminMode ? 'shared' : 'personal'
  if (targetScope === 'shared' && !isAdmin.value) {
    toast.error('只有管理员可以上传共享资料')
    return
  }
  const valid = files.filter((file) => {
    if (!ACCEPT.includes(extOf(file.name))) {
      toast.error(`《${file.name}》仅支持 pdf / doc / docx 格式`)
      return false
    }
    if (file.size > MAX_SIZE) {
      toast.error(`《${file.name}》超过 20MB，已跳过`)
      return false
    }
    return true
  })
  if (!valid.length) return
  uploading.value = true
  uploadPercent.value = 0
  try {
    for (const file of valid) {
      const data = await docApi.upload(
        file,
        { course: uploadCourse.value.trim(), chapter: uploadChapter.value.trim(), version: uploadVersion.value.trim() || '1.0' },
        (percent) => { uploadPercent.value = percent },
        targetScope
      )
      toast.success(`《${data.fileName}》已上传到${targetScope === 'shared' ? '共享资料库' : '我的资料'}，正在后台解析…`)
      startPolling(data.docId)
    }
    page.value = 1
    await loadDocs()
  } catch {
    /* 错误提示已统一处理 */
  } finally {
    uploading.value = false
    uploadPercent.value = 0
  }
}

async function switchScope(next) {
  if (scope.value === next) return
  scope.value = next
  page.value = 1
  selectedIds.value = []
  statusFilter.value = 'ALL'
  await loadDocs()
}

// C3 轮询：上传后每 2 秒查询一次，最多 60 次（契约 8.3 前端约定）
function startPolling(docId) {
  if (pollers.has(docId)) return
  const state = { attempts: 0, timer: null }
  state.timer = window.setInterval(async () => {
    state.attempts += 1
    try {
      const data = await docApi.detail(docId)
      const target = docs.value.find((item) => item.docId === docId)
      if (target) Object.assign(target, data)
      if (detail.value?.docId === docId) detail.value = data

      if (data.status === 'READY') {
        stopPolling(docId)
        toast.success(`《${data.fileName}》解析完成，可在智能问答中选择它增强回答`)
      } else if (data.status === 'FAILED') {
        stopPolling(docId)
        toast.error(data.failReason || '文档解析失败，请更换文件后重试')
      } else if (state.attempts >= MAX_POLL) {
        stopPolling(docId)
        toast.info('解析较慢，请稍后在资料列表查看')
      }
    } catch {
      if (state.attempts >= MAX_POLL) stopPolling(docId)
    }
  }, 2000)
  pollers.set(docId, state)
}

function stopPolling(docId) {
  const state = pollers.get(docId)
  if (state?.timer) window.clearInterval(state.timer)
  pollers.delete(docId)
}

function toggleSelect(doc) {
  if (doc.status !== 'READY') {
    toast.info('只有解析完成的资料才能用于问答')
    return
  }
  const index = selectedIds.value.indexOf(doc.docId)
  if (index > -1) {
    selectedIds.value.splice(index, 1)
    return
  }
  if (selectedIds.value.length >= 5) {
    toast.error('一次最多选择 5 篇资料用于增强回答')
    return
  }
  selectedIds.value.push(doc.docId)
}

function askSelected() {
  if (!selectedIds.value.length) {
    toast.info('请先勾选要提问的资料')
    return
  }
  router.push({ name: 'chat', query: { docs: selectedIds.value.join(',') } })
}

function askOne(doc) {
  router.push({ name: 'chat', query: { docs: String(doc.docId) } })
}

async function openDetail(doc) {
  detailOpen.value = true
  detailLoading.value = true
  detail.value = doc
  chunkPreview.value = false
  metaForm.value = { course: doc.course || '', chapter: doc.chapter || '', version: doc.version || '1.0' }
  try {
    detail.value = await docApi.detail(doc.docId)
    metaForm.value = {
      course: detail.value.course || '',
      chapter: detail.value.chapter || '',
      version: detail.value.version || '1.0'
    }
  } catch {
    /* 已统一提示 */
  } finally {
    detailLoading.value = false
  }
}

async function toggleFavorite(doc) {
  if (favoriteBusy.value) return
  favoriteBusy.value = doc.docId
  try {
    if (doc.favorite) {
      await favoriteApi.remove(doc.docId)
      doc.favorite = false
      toast.info('已取消收藏')
    } else {
      await favoriteApi.add(doc.docId)
      doc.favorite = true
      toast.success('已收藏到个人中心')
    }
    if (detail.value?.docId === doc.docId) detail.value.favorite = doc.favorite
  } catch {
    /* 已统一提示 */
  } finally {
    favoriteBusy.value = null
  }
}

async function saveMetadata() {
  if (!detail.value) return
  metaSaving.value = true
  try {
    const updated = await docApi.updateMetadata(detail.value.docId, {
      course: metaForm.value.course.trim(),
      chapter: metaForm.value.chapter.trim(),
      version: metaForm.value.version.trim() || '1.0'
    })
    detail.value = updated
    const target = docs.value.find((item) => item.docId === updated.docId)
    if (target) Object.assign(target, updated)
    toast.success('课程 / 章节 / 版本元数据已保存')
  } catch {
    /* 已统一提示 */
  } finally {
    metaSaving.value = false
  }
}

async function retryDoc(doc) {
  if (!doc || retrying.value) return
  retrying.value = true
  try {
    await docApi.retry(doc.docId)
    doc.status = 'PARSING'
    doc.failReason = null
    if (detail.value?.docId === doc.docId) {
      detail.value.status = 'PARSING'
      detail.value.failReason = null
    }
    toast.info('已重新提交解析，请稍候…')
    startPolling(doc.docId)
  } catch {
    /* 已统一提示 */
  } finally {
    retrying.value = false
  }
}

async function reindexDoc(doc) {
  if (!doc || reindexing.value) return
  reindexing.value = true
  try {
    const data = await docApi.reindex(doc.docId)
    toast.success(`索引已重建：${data.chunkCount ?? doc.chunkCount ?? 0} 个片段`)
    const latest = await docApi.detail(doc.docId)
    detail.value = latest
    const target = docs.value.find((item) => item.docId === doc.docId)
    if (target) Object.assign(target, latest)
  } catch {
    /* 已统一提示 */
  } finally {
    reindexing.value = false
  }
}

function openConfirm(doc) {
  confirmTarget.value = doc
  confirmOpen.value = true
}

function openDocFeedback(doc) {
  docFeedbackTarget.value = doc
  docFeedbackOpen.value = true
}

async function confirmDelete() {
  confirming.value = true
  const target = confirmTarget.value
  try {
    await docApi.remove(target.docId)
    stopPolling(target.docId)
    toast.success('资料已删除，本地文件、收藏与向量索引已清理')
    confirmOpen.value = false
    if (docs.value.length === 1 && page.value > 1) page.value -= 1
    await loadDocs()
  } catch {
    /* 已统一提示 */
  } finally {
    confirming.value = false
  }
}

function changePage(next) {
  page.value = next
  loadDocs()
}

onMounted(() => {
  if (props.adminMode) scope.value = 'shared'
  else if (route.query.scope === 'shared') scope.value = 'shared'
  loadDocs()
})

onBeforeUnmount(() => {
  for (const docId of [...pollers.keys()]) stopPolling(docId)
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <!-- 个人资料 / 默认共享资料库 -->
    <div v-if="!adminMode" class="card card-pad library-switch">
      <div class="row" style="justify-content: space-between; flex-wrap: wrap">
        <div class="tabs">
          <button class="tab" :class="{ active: scope === 'personal' }" @click="switchScope('personal')">
            <Icon name="user" :size="14" /> 我的资料
          </button>
          <button class="tab" :class="{ active: scope === 'shared' }" @click="switchScope('shared')">
            <Icon name="book" :size="14" /> 共享资料库
            <span class="default-badge">默认</span>
          </button>
        </div>
        <span class="small muted">
          {{ scope === 'shared' ? '管理员维护 · 所有用户共享' : '仅自己可见' }}
        </span>
      </div>
      <div v-if="scope === 'shared'" class="library-tip">
        <Icon name="info" :size="15" />
        <span v-if="isAdmin">
          共享资料库由管理员在管理后台维护；当前页面对所有用户只读，你可以查看、收藏并基于它提问。
          <router-link :to="{ name: 'adminSharedDocs' }" style="margin-left: 4px; font-weight: 700">前往管理后台维护 →</router-link>
        </span>
        <span v-else>共享资料库由管理员维护，所有用户共享；你可以查看、收藏并基于它提问，不能修改或删除。</span>
      </div>
    </div>

    <!-- 上传区（C1） -->
    <div v-if="canUpload" class="card card-pad">
      <div class="upload-target-line">
        <Icon name="upload" :size="14" />
        <span>当前上传到：</span>
        <b :class="{ shared: scope === 'shared' }">{{ uploadTargetLabel }}</b>
      </div>
      <div class="upload-meta">
        <label class="field">
          <span>课程（可选）</span>
          <input v-model="uploadCourse" class="input" maxlength="100" placeholder="如：计算机网络" />
        </label>
        <label class="field">
          <span>章节（可选）</span>
          <input v-model="uploadChapter" class="input" maxlength="100" placeholder="如：传输层" />
        </label>
        <label class="field">
          <span>资料版本</span>
          <input v-model="uploadVersion" class="input" maxlength="50" placeholder="1.0" />
        </label>
      </div>
      <div
        class="dropzone"
        :class="{ over: dragOver }"
        @click="pickFile"
        @dragover.prevent="dragOver = true"
        @dragleave.prevent="dragOver = false"
        @drop.prevent="onDrop"
      >
        <div class="dz-icon"><Icon name="upload" :size="22" /></div>
        <div class="dz-title">{{ uploading ? '正在上传…' : '点击选择文件，或把 PDF / Word 拖到这里（支持多选批量导入）' }}</div>
        <div class="dz-sub">支持 pdf / doc / docx，单个文件不超过 20MB；可同时填写课程/章节/版本，上传后自动解析并建立检索索引</div>
      </div>
      <input ref="fileInput" type="file" accept=".pdf,.doc,.docx" multiple style="display: none" @change="onFileChange" />

      <div v-if="uploading" class="upload-progress">
        <span class="small muted" style="width: 64px">上传中</span>
        <div class="progress"><span :style="{ width: `${uploadPercent}%` }"></span></div>
        <span class="small muted" style="width: 38px; text-align: right">{{ uploadPercent }}%</span>
      </div>
      <div class="small muted" style="margin-top: 10px">
        提示：.doc 需要服务器安装 LibreOffice 才能解析，建议优先上传 .pdf / .docx。
      </div>
    </div>

    <!-- 列表区（C2 / C3 / C4） -->
    <div class="card">
      <div class="card-head">
        <h3>
          <Icon :name="scope === 'shared' ? 'book' : 'doc'" :size="16" />
          {{ scopeTitle }}（{{ total }}）
          <span v-if="scope === 'shared'" class="chip chip-success" style="font-weight: 500">所有用户共享</span>
        </h3>
        <div class="row" style="gap: 8px">
          <div class="tabs">
            <button class="tab" :class="{ active: statusFilter === 'ALL' }" @click="statusFilter = 'ALL'">全部</button>
            <button class="tab" :class="{ active: statusFilter === 'READY' }" @click="statusFilter = 'READY'">可用于问答</button>
            <button class="tab" :class="{ active: statusFilter === 'PARSING' }" @click="statusFilter = 'PARSING'">解析中</button>
            <button class="tab" :class="{ active: statusFilter === 'FAILED' }" @click="statusFilter = 'FAILED'">失败</button>
          </div>
          <button class="btn btn-sm btn-primary" :disabled="!selectedIds.length" @click="askSelected">
            <Icon name="chat" :size="14" /> 基于选中资料提问（{{ selectedIds.length }}）
          </button>
          <button class="btn btn-sm" :disabled="loading" @click="loadDocs"><Icon name="refresh" :size="14" /> 刷新</button>
        </div>
      </div>

      <div v-if="loading && !docs.length" class="loading-block"><span class="spinner"></span> 加载中…</div>
      <EmptyState
        v-else-if="!docs.length"
        icon="inbox"
        :title="scope === 'shared' ? '共享资料库还是空的' : '资料库还是空的'"
        :hint="scope === 'shared'
          ? (adminMode ? '在下方上传课程资料，解析完成后所有用户都能在智能问答中选择它。' : '共享资料库暂无资料，请等待管理员在管理后台上传，或先使用我的资料。')
          : '上传第一份课程资料（PDF / Word），解析完成后就能在对话页选择它来提问，回答会附带原文引用。'"
      />
      <EmptyState
        v-else-if="!filteredDocs.length"
        icon="inbox"
        title="本页没有符合筛选条件的资料"
        hint="可以切换筛选条件，或翻到其他页查看。"
      />

      <div v-else class="list">
        <div v-for="doc in filteredDocs" :key="doc.docId" class="doc-row">
          <input
            type="checkbox"
            style="width: 16px; height: 16px; accent-color: var(--primary); cursor: pointer"
            :checked="selectedIds.includes(doc.docId)"
            :title="doc.status === 'READY' ? '选择用于增强回答' : '解析完成后才能选择'"
            @change="toggleSelect(doc)"
          />
          <div class="doc-icon" :class="doc.fileType">{{ String(doc.fileType || '').toUpperCase() }}</div>
          <div class="grow" style="min-width: 0">
            <div class="title" style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ doc.fileName }}</div>
            <div class="desc">
              <span v-if="doc.shared" class="meta-chip shared-chip">共享</span>
              <span class="meta-chip">{{ doc.course || '未分类课程' }}</span>
              <span class="meta-chip">{{ doc.chapter || '未设置章节' }}</span>
              <span class="meta-chip">v{{ doc.version || '1.0' }}</span>
              {{ formatFileSize(doc.fileSize) }} · {{ formatDateTime(doc.createTime) }}
              <span v-if="doc.chunkCount"> · {{ doc.chunkCount }} 个片段</span>
              <span v-if="doc.knowledgePoints?.length"> · 知识点：{{ doc.knowledgePoints.slice(0, 3).join('、') }}</span>
            </div>
          </div>
          <span class="chip" :class="`chip-${docStatus(doc.status).tone}`">
            <span v-if="doc.status === 'PARSING'" class="spinner" style="width: 11px; height: 11px; border-width: 1.6px"></span>
            {{ docStatus(doc.status).text }}
          </span>
          <div class="row" style="gap: 6px">
            <button
              class="btn btn-sm fav-btn"
              :class="{ on: doc.favorite }"
              :title="doc.favorite ? '取消收藏' : '收藏资料'"
              :disabled="favoriteBusy === doc.docId"
              @click="toggleFavorite(doc)"
            ><Icon name="star" :size="14" /></button>
            <button class="btn btn-sm" @click="openDetail(doc)"><Icon name="eye" :size="14" /> 详情</button>
            <button v-if="doc.shared && !adminMode" class="btn btn-sm" title="反馈默认资料库错误" @click="openDocFeedback(doc)">
              <Icon name="alert" :size="14" /> 纠错
            </button>
            <button class="btn btn-sm" :disabled="doc.status !== 'READY'" @click="askOne(doc)">
              <Icon name="chat" :size="14" /> 去提问
            </button>
            <button v-if="canManageDoc(doc)" class="btn btn-sm btn-danger" title="删除资料" @click="openConfirm(doc)"><Icon name="trash" :size="14" /></button>
          </div>
        </div>
      </div>

      <PagerBar v-if="total > pageSize" :page="page" :page-size="pageSize" :total="total" @update:page="changePage" />
    </div>

    <!-- 详情弹窗（C3） -->
    <ModalDialog v-model:open="detailOpen" title="资料详情" width="760px">
      <div v-if="detail" class="col" style="gap: 12px">
        <div class="row" style="gap: 10px">
          <div class="doc-icon" :class="detail.fileType">{{ String(detail.fileType || '').toUpperCase() }}</div>
          <div class="grow">
            <div style="font-weight: 650; word-break: break-all">{{ detail.fileName }}</div>
            <div class="small muted" style="margin-top: 3px">
              {{ formatFileSize(detail.fileSize) }} · 上传于 {{ formatDateTime(detail.createTime) }}
            </div>
          </div>
          <span class="chip" :class="`chip-${docStatus(detail.status).tone}`">{{ docStatus(detail.status).text }}</span>
        </div>

        <div v-if="detail.shared" class="answer-box" style="border-style: solid">
          <b>默认共享资料</b>：所有用户都可以查看、收藏并基于它提问。
          <span v-if="detailManageable">你是管理员，可以维护该资料。</span>
          <span v-else>该资料由管理员在管理后台维护，当前为只读状态。</span>
        </div>

        <div class="meta-editor">
          <label class="field">
            <span>课程</span>
            <input v-model="metaForm.course" class="input" maxlength="100" placeholder="课程名称" :disabled="!detailManageable" />
          </label>
          <label class="field">
            <span>章节</span>
            <input v-model="metaForm.chapter" class="input" maxlength="100" placeholder="章节名称" :disabled="!detailManageable" />
          </label>
          <label class="field">
            <span>版本</span>
            <input v-model="metaForm.version" class="input" maxlength="50" placeholder="1.0" :disabled="!detailManageable" />
          </label>
          <button v-if="detailManageable" class="btn btn-sm btn-primary" :disabled="metaSaving" @click="saveMetadata">
            <Icon name="save" :size="14" /> {{ metaSaving ? '保存中…' : '保存元数据' }}
          </button>
        </div>

        <div class="row" style="gap: 8px; flex-wrap: wrap">
          <button v-if="detailManageable && detail.status === 'READY'" class="btn btn-sm" :disabled="reindexing" @click="reindexDoc(detail)">
            <Icon name="refresh" :size="14" /> {{ reindexing ? '重建中…' : '索引重建' }}
          </button>
          <button v-if="detail.status === 'READY'" class="btn btn-sm" @click="chunkPreview = !chunkPreview">
            <Icon name="lab" :size="14" /> {{ chunkPreview ? '收起分块预览' : '分块预览与对比' }}
          </button>
          <button v-if="detailManageable && detail.status === 'FAILED'" class="btn btn-sm btn-primary" :disabled="retrying" @click="retryDoc(detail)">
            <Icon name="refresh" :size="14" /> {{ retrying ? '提交中…' : '重试解析' }}
          </button>
          <button class="btn btn-sm fav-btn" :class="{ on: detail.favorite }" @click="toggleFavorite(detail)">
            <Icon name="star" :size="14" /> {{ detail.favorite ? '已收藏' : '收藏资料' }}
          </button>
          <button v-if="detail.shared && !adminMode" class="btn btn-sm" @click="openDocFeedback(detail)">
            <Icon name="alert" :size="14" /> 反馈资料错误
          </button>
        </div>

        <div v-if="detailLoading" class="loading-block"><span class="spinner"></span> 获取最新状态…</div>

        <div v-if="detail.status === 'PARSING'" class="answer-box" style="border-style: solid">
          文档正在后台解析并建立索引，完成后状态会自动变为「可用于问答」。
        </div>
        <div v-if="detail.status === 'FAILED'" class="answer-box" style="border-color: #f7bcbc; background: #fff5f5">
          <div class="label" style="color: var(--danger)">解析失败原因</div>
          <div class="text">{{ detail.failReason || '文档解析失败，请更换文件后重试' }}</div>
        </div>

        <div v-if="detail.summary">
          <div class="small" style="font-weight: 700; color: var(--text-2); margin-bottom: 6px">内容摘要</div>
          <div style="font-size: 13.6px; line-height: 1.85; color: var(--text-2)">{{ detail.summary }}</div>
        </div>

        <div v-if="detail.knowledgePoints?.length">
          <div class="small" style="font-weight: 700; color: var(--text-2); margin-bottom: 8px">涉及知识点（{{ detail.knowledgePoints.length }}）</div>
          <div class="row-wrap">
            <span v-for="point in detail.knowledgePoints" :key="point" class="chip chip-primary">{{ point }}</span>
          </div>
        </div>

        <div class="row small muted" style="gap: 16px">
          <span>切块数量：{{ detail.chunkCount ?? '—' }}</span>
          <span>文件类型：{{ detail.fileType }}</span>
        </div>

        <div v-if="chunkPreview && detail.status === 'READY'" class="chunk-preview-box">
          <div class="section-title"><Icon name="lab" :size="15" /> 分块策略预览与对比</div>
          <ChunkPreviewPanel :doc-id="detail.docId" />
        </div>
      </div>
      <template #footer>
        <button class="btn" @click="detailOpen = false">关闭</button>
        <button class="btn btn-primary" :disabled="detail?.status !== 'READY'" @click="askOne(detail); detailOpen = false">
          <Icon name="chat" :size="14" /> 基于该资料提问
        </button>
      </template>
    </ModalDialog>

    <DocFeedbackModal v-model:open="docFeedbackOpen" :doc="docFeedbackTarget" />

    <!-- 删除确认（C4） -->
    <ModalDialog v-model:open="confirmOpen" title="删除资料" width="440px">
      <p style="line-height: 1.8">
        确定删除「<b>{{ confirmTarget?.fileName }}</b>」吗？删除后本地文件、所有用户的收藏与向量数据都会被清理，该资料将无法再用于问答。
      </p>
      <template #footer>
        <button class="btn" @click="confirmOpen = false">取消</button>
        <button class="btn btn-danger" :disabled="confirming" @click="confirmDelete">
          {{ confirming ? '删除中…' : '确认删除' }}
        </button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.library-switch { display: flex; flex-direction: column; gap: 10px; }
.default-badge { margin-left: 5px; padding: 1px 6px; border-radius: 99px; background: #e7f7ef; color: #14724b; font-size: 10px; font-weight: 700; }
.library-tip { display: flex; gap: 8px; align-items: flex-start; padding: 9px 11px; border-radius: 10px; background: #f1fbf6; color: #23624a; font-size: 12.5px; line-height: 1.7; }
.upload-target-line { display: flex; align-items: center; gap: 5px; margin-bottom: 11px; color: var(--text-2); font-size: 12.5px; }
.upload-target-line b { color: var(--primary-600); }
.upload-target-line b.shared { color: #14724b; }
.upload-meta { display: grid; grid-template-columns: 1fr 1fr 150px; gap: 10px; margin-bottom: 12px; }
.upload-meta .field { display: flex; flex-direction: column; gap: 5px; font-size: 12px; color: var(--text-2); }
.meta-chip { display: inline-block; margin-right: 6px; padding: 1px 6px; border-radius: 5px; background: #eef2ff; color: #5563c9; font-size: 10.5px; }
.meta-chip.shared-chip { background: #e7f7ef; color: #14724b; font-weight: 700; }
.fav-btn.on { border-color: #f3c44d; color: #b37a00; background: #fff8e3; }
.meta-editor { display: grid; grid-template-columns: 1fr 1fr 120px auto; gap: 8px; align-items: end; padding: 10px; border: 1px solid var(--line); border-radius: 12px; background: #fbfbfe; }
.meta-editor .field { display: flex; flex-direction: column; gap: 4px; font-size: 11.5px; color: var(--text-3); }
.meta-editor .input { padding: 7px 9px; font-size: 12.5px; }
.chunk-preview-box { border: 1px solid #d9def8; border-radius: 12px; padding: 12px; background: #fafaff; }
.section-title { display: flex; align-items: center; gap: 6px; font-weight: 700; color: var(--primary-600); margin-bottom: 11px; font-size: 13px; }
@media (max-width: 760px) { .upload-meta { grid-template-columns: 1fr; } .meta-editor { grid-template-columns: 1fr 1fr; } }
</style>
