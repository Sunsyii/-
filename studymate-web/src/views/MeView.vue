<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import DocFeedbackModal from '../components/DocFeedbackModal.vue'
import { analyticsApi, docApi, generateApi, userApi } from '../api'
import { auth } from '../store/auth'
import { docStatus, formatDateTime, formatFileSize, recordType } from '../utils/format'

const router = useRouter()
const loading = ref(true)
const overview = ref(null)
const profile = ref(null)
const personalDocs = ref([])
const sharedDocs = ref([])
const questionRecords = ref([])
const exerciseRecords = ref([])
const adviceRecords = ref([])
const summaryRecords = ref([])
const recordTab = ref('question')
const docFeedbackOpen = ref(false)
const docFeedbackTarget = ref(null)

const displayName = computed(() => profile.value?.nickname || auth.user?.nickname || auth.user?.username || '同学')
const initial = computed(() => String(displayName.value).slice(0, 1))
const avatar = computed(() => profile.value?.avatar || auth.user?.avatar || '')

const recordTabs = computed(() => [
  { key: 'question', label: '提问记录', icon: 'chat', count: questionRecords.value.length },
  { key: 'exercise', label: '习题记录', icon: 'target', count: exerciseRecords.value.length },
  { key: 'advice', label: '学习建议', icon: 'sparkles', count: adviceRecords.value.length },
  { key: 'summary', label: '知识点总结', icon: 'book', count: summaryRecords.value.length }
])

const activeRecords = computed(() => {
  if (recordTab.value === 'exercise') return exerciseRecords.value
  if (recordTab.value === 'advice') return adviceRecords.value
  if (recordTab.value === 'summary') return summaryRecords.value
  return questionRecords.value
})

const activeTabLabel = computed(() => recordTabs.value.find((item) => item.key === recordTab.value)?.label || '记录')

async function loadAll() {
  loading.value = true
  try {
    const [ov, prof, personal, shared, q, qa, exercise, advice, summary] = await Promise.all([
      analyticsApi.overview(),
      userApi.profile(),
      docApi.list({ scope: 'personal', page: 1, pageSize: 50 }),
      docApi.list({ scope: 'shared', page: 1, pageSize: 50 }),
      analyticsApi.records({ type: 'question', page: 1, pageSize: 50 }),
      analyticsApi.records({ type: 'doc_qa', page: 1, pageSize: 50 }),
      generateApi.records({ type: 'exercise', page: 1, pageSize: 50 }),
      generateApi.records({ type: 'advice', page: 1, pageSize: 50 }),
      generateApi.records({ type: 'summary', page: 1, pageSize: 50 })
    ])
    overview.value = ov || {}
    profile.value = prof || null
    personalDocs.value = personal?.records || []
    sharedDocs.value = shared?.records || []
    questionRecords.value = [...(q?.records || []), ...(qa?.records || [])]
      .sort((a, b) => String(b.createTime || '').localeCompare(String(a.createTime || '')))
    exerciseRecords.value = exercise?.records || []
    adviceRecords.value = advice?.records || []
    summaryRecords.value = summary?.records || []
  } catch {
    /* 统一错误提示 */
  } finally {
    loading.value = false
  }
}

function askDoc(doc) {
  router.push({ name: 'chat', query: { docs: String(doc.docId) } })
}

function openRecord(record) {
  if (record.recordType) {
    router.push({ name: 'chat', query: { session: String(record.refId) } })
  } else {
    router.push({ name: 'generate', query: { tab: 'records', record: String(record.recordId) } })
  }
}

function openDocFeedback(doc) {
  docFeedbackTarget.value = doc
  docFeedbackOpen.value = true
}

onMounted(loadAll)
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="card card-pad me-hero">
      <div class="row" style="gap: 16px; flex-wrap: wrap; align-items: center">
        <div class="me-avatar">
          <img v-if="avatar" :src="avatar" alt="头像" />
          <span v-else>{{ initial }}</span>
        </div>
        <div class="grow" style="min-width: 220px">
          <h3 style="margin: 0 0 4px; font-size: 21px">{{ displayName }}</h3>
          <div class="small muted" style="line-height: 1.7">
            @{{ auth.user?.username }}
            <span v-if="profile?.major"> · {{ profile.major }}</span>
            <span v-if="profile?.grade"> · {{ profile.grade }}</span>
            <span v-if="profile?.email"> · {{ profile.email }}</span>
          </div>
        </div>
        <div class="row" style="gap: 8px; flex-wrap: wrap">
          <router-link class="btn btn-sm" :to="{ name: 'profile' }"><Icon name="edit" :size="14" /> 账号设置</router-link>
          <router-link class="btn btn-sm" :to="{ name: 'community' }"><Icon name="chat" :size="14" /> 去学习社区</router-link>
          <button class="btn btn-sm" :disabled="loading" @click="loadAll"><Icon name="refresh" :size="14" /> 刷新</button>
        </div>
      </div>
      <div class="me-stats">
        <div><span>提问总数</span><b>{{ overview?.totalQuestions ?? 0 }}</b></div>
        <div><span>可用资料</span><b>{{ overview?.totalDocs ?? 0 }}</b></div>
        <div><span>练习题</span><b>{{ overview?.totalExercises ?? 0 }}</b></div>
        <div><span>活跃天数</span><b>{{ overview?.activeDays ?? 0 }}</b></div>
        <div><span>首次使用</span><b class="date">{{ overview?.firstUseDate || '—' }}</b></div>
      </div>
    </div>

    <div v-if="loading" class="card loading-block"><span class="spinner"></span> 正在整理你的个人空间…</div>
    <template v-else>
      <div class="grid grid-2" style="align-items: start; gap: 16px">
        <!-- 个人数据库 -->
        <div class="card">
          <div class="card-head">
            <h3><Icon name="doc" :size="16" /> 我的个人数据库（{{ personalDocs.length }}）</h3>
            <router-link class="btn btn-sm" :to="{ name: 'docs' }">管理我的资料</router-link>
          </div>
          <div v-if="!personalDocs.length" class="empty" style="padding: 28px 16px">
            <div class="empty-icon"><Icon name="inbox" :size="20" /></div>
            <h4>还没有个人资料</h4>
            <p>在「我的资料库 → 我的资料」上传 PDF / Word，解析完成后会出现在这里。</p>
          </div>
          <div v-else class="me-doc-list">
            <div v-for="doc in personalDocs" :key="doc.docId" class="me-doc-row">
              <div class="doc-icon" :class="doc.fileType">{{ String(doc.fileType || '').toUpperCase() }}</div>
              <div class="grow" style="min-width: 0">
                <div class="me-doc-title">{{ doc.fileName }}</div>
                <div class="small muted me-doc-meta">
                  <span class="meta-chip">{{ doc.course || '未分类课程' }}</span>
                  <span class="meta-chip">{{ doc.chapter || '未设置章节' }}</span>
                  <span class="meta-chip">v{{ doc.version || '1.0' }}</span>
                  {{ formatFileSize(doc.fileSize) }}
                </div>
              </div>
              <span class="chip" :class="`chip-${docStatus(doc.status).tone}`">{{ docStatus(doc.status).text }}</span>
              <button class="btn btn-sm" :disabled="doc.status !== 'READY'" @click="askDoc(doc)"><Icon name="chat" :size="13" /> 提问</button>
            </div>
          </div>
        </div>

        <!-- 默认数据库 -->
        <div class="card">
          <div class="card-head">
            <h3><Icon name="book" :size="16" /> 默认数据库（{{ sharedDocs.length }}）<span class="read-only-chip"><Icon name="lock" :size="11" /> 只读</span></h3>
            <router-link class="btn btn-sm" :to="{ name: 'docs', query: { scope: 'shared' } }">查看默认数据库</router-link>
          </div>
          <div class="default-note">
            <Icon name="info" :size="14" />
            <span>默认数据库由管理员维护，所有用户共享，普通用户不可修改。发现资料错误时，可以点击「反馈错误」提交给管理员。</span>
          </div>
          <div v-if="!sharedDocs.length" class="empty" style="padding: 24px 16px">
            <div class="empty-icon"><Icon name="book" :size="20" /></div>
            <h4>默认数据库还没有资料</h4>
          <p>请等待管理员在「管理后台 → 共享资料库」中上传。</p>
          </div>
          <div v-else class="me-doc-list">
            <div v-for="doc in sharedDocs" :key="doc.docId" class="me-doc-row">
              <div class="doc-icon" :class="doc.fileType">{{ String(doc.fileType || '').toUpperCase() }}</div>
              <div class="grow" style="min-width: 0">
                <div class="me-doc-title">{{ doc.fileName }}</div>
                <div class="small muted me-doc-meta">
                  <span class="meta-chip shared-chip">共享</span>
                  <span class="meta-chip">{{ doc.course || '未分类课程' }}</span>
                  <span class="meta-chip">v{{ doc.version || '1.0' }}</span>
                  {{ formatFileSize(doc.fileSize) }}
                </div>
              </div>
              <span class="chip" :class="`chip-${docStatus(doc.status).tone}`">{{ docStatus(doc.status).text }}</span>
              <button class="btn btn-sm" :disabled="doc.status !== 'READY'" title="基于该资料提问" @click="askDoc(doc)"><Icon name="chat" :size="13" /></button>
              <button class="btn btn-sm" title="反馈资料错误" @click="openDocFeedback(doc)"><Icon name="alert" :size="13" /> 反馈</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 学习记录 -->
      <div class="card">
        <div class="card-head" style="flex-wrap: wrap; gap: 10px">
          <h3><Icon name="clock" :size="16" /> 我的学习记录</h3>
          <div class="tabs">
            <button v-for="item in recordTabs" :key="item.key" class="tab" :class="{ active: recordTab === item.key }" @click="recordTab = item.key">
              <Icon :name="item.icon" :size="13" /> {{ item.label }}（{{ item.count }}）
            </button>
          </div>
        </div>
        <div v-if="!activeRecords.length" class="empty" style="padding: 30px 16px">
          <div class="empty-icon"><Icon name="clock" :size="20" /></div>
          <h4>还没有{{ activeTabLabel }}</h4>
          <p>完成过一次相应的学习活动后，记录会出现在这里。</p>
        </div>
        <div v-else class="me-record-list">
          <div v-for="(record, index) in activeRecords" :key="`${recordTab}-${record.recordId || record.refId || index}-${index}`" class="me-record-row" @click="openRecord(record)">
            <span class="chip" :class="`chip-${recordType(record.recordType || record.type).tone}`">{{ recordType(record.recordType || record.type).text }}</span>
            <div class="grow" style="min-width: 0">
              <div class="me-record-title">{{ record.title }}</div>
              <div class="small muted me-record-meta">
                {{ formatDateTime(record.createTime) }}
                <template v-if="record.brief"> · {{ record.brief }}</template>
              </div>
            </div>
            <span class="small muted">查看 <Icon name="right" :size="12" /></span>
          </div>
        </div>
        <div class="me-more">
          <router-link class="small link" :to="{ name: 'analytics' }">查看完整学习分析</router-link>
          <span class="small muted"> · </span>
          <router-link class="small link" :to="{ name: 'generate', query: { tab: 'records' } }">查看全部生成记录</router-link>
        </div>
      </div>
    </template>

    <DocFeedbackModal v-model:open="docFeedbackOpen" :doc="docFeedbackTarget" />
  </div>
</template>

<style scoped>
.eyebrow { display: inline-flex; align-items: center; gap: 6px; color: var(--primary-600); font-size: 11.5px; font-weight: 750; letter-spacing: .06em; }
.me-hero { background: linear-gradient(135deg, #ffffff 0%, #f7f7ff 60%, #f1f4ff 100%); }
.me-avatar { width: 64px; height: 64px; flex-shrink: 0; border-radius: 19px; overflow: hidden; display: grid; place-items: center; background: var(--gradient); color: #fff; font-size: 24px; font-weight: 700; box-shadow: 0 8px 20px rgba(99, 102, 241, .24); }
.me-avatar img { width: 100%; height: 100%; object-fit: cover; }
.me-stats { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 9px; margin-top: 16px; }
.me-stats > div { border: 1px solid var(--line); border-radius: 11px; padding: 10px 12px; background: #fff; display: flex; flex-direction: column; gap: 3px; }
.me-stats span { color: var(--text-3); font-size: 11.5px; }
.me-stats b { color: var(--text-1); font-size: 22px; line-height: 1.2; }
.me-stats b.date { font-size: 15px; padding-top: 5px; }
.me-doc-list { max-height: 410px; overflow: auto; }
.me-doc-row { display: flex; align-items: center; gap: 9px; padding: 10px 15px; border-bottom: 1px solid var(--line); }
.me-doc-row:last-child { border-bottom: 0; }
.me-doc-title { font-size: 12.8px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.me-doc-meta { margin-top: 4px; line-height: 1.7; }
.meta-chip { display: inline-block; margin-right: 5px; padding: 1px 6px; border-radius: 5px; background: #eef2ff; color: #5563c9; font-size: 10.5px; }
.meta-chip.shared-chip { background: #e7f7ef; color: #14724b; font-weight: 700; }
.read-only-chip { display: inline-flex; align-items: center; gap: 3px; margin-left: 6px; padding: 1px 7px; border-radius: 99px; background: #f2f3f8; color: var(--text-3); font-size: 10.5px; font-weight: 500; }
.default-note { display: flex; align-items: flex-start; gap: 7px; margin: 0 15px 4px; padding: 8px 10px; border-radius: 9px; background: #f6fbf8; color: #2a664d; font-size: 11.8px; line-height: 1.65; }
.me-record-list { max-height: 390px; overflow: auto; }
.me-record-row { display: flex; align-items: center; gap: 10px; padding: 10px 16px; border-bottom: 1px solid var(--line); cursor: pointer; }
.me-record-row:hover { background: #fbfbff; }
.me-record-row:last-child { border-bottom: 0; }
.me-record-title { font-size: 13px; font-weight: 650; }
.me-record-meta { margin-top: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.me-more { padding: 10px 16px 13px; border-top: 1px solid var(--line); }
@media (max-width: 900px) { .me-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
