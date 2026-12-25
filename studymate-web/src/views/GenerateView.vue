<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import EmptyState from '../components/EmptyState.vue'
import PagerBar from '../components/PagerBar.vue'
import ModalDialog from '../components/ModalDialog.vue'
import MarkdownText from '../components/MarkdownText.vue'
import ExerciseList from '../components/ExerciseList.vue'
import { analyticsApi, docApi, generateApi } from '../api'
import { toast } from '../utils/toast'
import { DIFFICULTY_LABEL, QUESTION_TYPE_LABEL, formatDateTime, recordType } from '../utils/format'

const route = useRoute()
const router = useRouter()

const tab = ref('exercise')
const tabs = [
  { key: 'exercise', label: '练习题' },
  { key: 'summary', label: '知识点总结' },
  { key: 'advice', label: '学习建议' },
  { key: 'records', label: '生成记录' }
]

/* ---------- D1 练习题 ---------- */
const exerciseForm = reactive({ knowledgePoint: '', docId: '', count: 5, difficulty: 'medium', questionType: 'mixed' })
const exerciseLoading = ref(false)
const exerciseResult = ref(null)
const suggestions = ref([])
const readyDocs = ref([])

/* ---------- D2 总结 ---------- */
const summaryPoint = ref('')
const summaryDocId = ref('')
const summaryLoading = ref(false)
const summaryResult = ref(null)

/* ---------- D3 建议 ---------- */
const advicePoints = ref([])
const adviceInput = ref('')
const adviceLoading = ref(false)
const adviceResult = ref(null)
const weakLoading = ref(false)

/* ---------- D4 / D5 生成记录 ---------- */
const records = ref([])
const recordsTotal = ref(0)
const recordsPage = ref(1)
const recordsPageSize = 8
const recordsType = ref('')
const recordsLoading = ref(false)
const detailOpen = ref(false)
const detailLoading = ref(false)
const recordDetail = ref(null)

const adviceCount = computed(() => advicePoints.value.length)

watch(tab, (value) => {
  const query = { ...route.query, tab: value }
  delete query.points
  delete query.record
  router.replace({ name: 'generate', query })
  if (value === 'records' && !records.value.length) loadRecords()
})

async function loadSuggestions() {
  try {
    const items = await analyticsApi.knowledgePoints(8)
    suggestions.value = items.filter((item) => item.name).slice(0, 8)
  } catch {
    suggestions.value = []
  }
}

async function loadReadyDocs() {
  try {
    const data = await docApi.list({ page: 1, pageSize: 50 })
    readyDocs.value = (data?.records || []).filter((doc) => doc.status === 'READY')
  } catch {
    readyDocs.value = []
  }
}

async function generateExercise() {
  if (!exerciseForm.knowledgePoint.trim()) {
    toast.error('请输入知识点，例如「TCP 三次握手」')
    return
  }
  if (exerciseForm.count < 1 || exerciseForm.count > 10) {
    toast.error('题目数量需在 1~10 之间')
    return
  }
  exerciseLoading.value = true
  exerciseResult.value = null
  try {
    exerciseResult.value = await generateApi.exercise({
      knowledgePoint: exerciseForm.knowledgePoint.trim(),
      docIds: exerciseForm.docId ? [Number(exerciseForm.docId)] : [],
      count: Number(exerciseForm.count),
      difficulty: exerciseForm.difficulty,
      questionType: exerciseForm.questionType
    })
    toast.success('练习题生成完成，记得用「已掌握 / 未掌握」自评')
    loadSuggestions()
  } catch {
    /* 已统一提示 */
  } finally {
    exerciseLoading.value = false
  }
}

async function generateSummary() {
  if (!summaryPoint.value.trim()) {
    toast.error('请输入要总结的知识点')
    return
  }
  summaryLoading.value = true
  summaryResult.value = null
  try {
    summaryResult.value = await generateApi.summary({
      knowledgePoint: summaryPoint.value.trim(),
      docIds: summaryDocId.value ? [Number(summaryDocId.value)] : []
    })
    toast.success('知识点总结已生成')
  } catch {
    /* 已统一提示 */
  } finally {
    summaryLoading.value = false
  }
}

function addAdvicePoint() {
  const value = adviceInput.value.trim()
  if (!value) return
  if (advicePoints.value.length >= 10) {
    toast.error('最多 10 个薄弱知识点')
    return
  }
  if (value.length > 50) {
    toast.error('单个知识点不超过 50 字')
    return
  }
  if (!advicePoints.value.includes(value)) advicePoints.value.push(value)
  adviceInput.value = ''
}

function removeAdvicePoint(point) {
  advicePoints.value = advicePoints.value.filter((item) => item !== point)
}

async function importWeakPoints() {
  weakLoading.value = true
  try {
    const items = await analyticsApi.weakPoints()
    if (!items.length) {
      toast.info('暂无薄弱点数据：先做几道练习题并反馈掌握情况吧')
      return
    }
    advicePoints.value = items.slice(0, 10).map((item) => item.name)
    toast.success(`已导入 ${advicePoints.value.length} 个薄弱知识点`)
  } catch {
    /* 已统一提示 */
  } finally {
    weakLoading.value = false
  }
}

async function generateAdvice() {
  if (!advicePoints.value.length) {
    toast.error('请至少填写 1 个薄弱知识点')
    return
  }
  adviceLoading.value = true
  adviceResult.value = null
  try {
    adviceResult.value = await generateApi.advice({ weakPoints: [...advicePoints.value] })
    toast.success('学习建议与计划已生成')
  } catch {
    /* 已统一提示 */
  } finally {
    adviceLoading.value = false
  }
}

async function loadRecords() {
  recordsLoading.value = true
  try {
    const data = await generateApi.records({
      type: recordsType.value || undefined,
      page: recordsPage.value,
      pageSize: recordsPageSize
    })
    records.value = data?.records || []
    recordsTotal.value = data?.total || 0
  } finally {
    recordsLoading.value = false
  }
}

function changeRecordsType(type) {
  recordsType.value = type
  recordsPage.value = 1
  loadRecords()
}

function changeRecordsPage(next) {
  recordsPage.value = next
  loadRecords()
}

async function openRecord(recordId) {
  detailOpen.value = true
  detailLoading.value = true
  recordDetail.value = null
  try {
    recordDetail.value = await generateApi.recordDetail(recordId)
  } catch {
    detailOpen.value = false
  } finally {
    detailLoading.value = false
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text || '')
    toast.success('已复制到剪贴板')
  } catch {
    toast.error('复制失败，请手动选择文本复制')
  }
}

onMounted(async () => {
  const queryTab = typeof route.query.tab === 'string' ? route.query.tab : ''
  if (tabs.some((item) => item.key === queryTab)) tab.value = queryTab
  if (typeof route.query.points === 'string' && route.query.points) {
    tab.value = 'advice'
    advicePoints.value = route.query.points
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean)
      .slice(0, 10)
  }
  if (route.query.record) {
    tab.value = 'records'
    await openRecord(Number(route.query.record))
    loadRecords()
  } else if (tab.value === 'records') {
    loadRecords()
  }
  loadSuggestions()
  loadReadyDocs()
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="tabs" style="align-self: flex-start">
      <button v-for="item in tabs" :key="item.key" class="tab" :class="{ active: tab === item.key }" @click="tab = item.key">
        {{ item.label }}
      </button>
    </div>

    <!-- D1 练习题 -->
    <div v-show="tab === 'exercise'" class="split">
      <div class="card">
        <div class="card-head"><h3><Icon name="sparkles" :size="16" /> 生成练习题</h3></div>
        <div class="card-body">
          <form class="col" style="gap: 13px" @submit.prevent="generateExercise">
            <div class="field">
              <label>知识点</label>
              <input v-model="exerciseForm.knowledgePoint" class="input" placeholder="例如：TCP 三次握手" maxlength="50" />
            </div>
            <div v-if="suggestions.length" class="row-wrap">
              <button
                v-for="item in suggestions"
                :key="item.name"
                type="button"
                class="chip chip-primary"
                style="border: none; cursor: pointer"
                @click="exerciseForm.knowledgePoint = item.name"
              >
                {{ item.name }}
              </button>
            </div>
            <div class="field">
              <label>参考资料（可选，基于课程资料出题）</label>
              <select v-model="exerciseForm.docId" class="select">
                <option value="">不指定：仅按知识点生成</option>
                <option v-for="doc in readyDocs" :key="doc.docId" :value="doc.docId">{{ doc.fileName }}（{{ doc.course || '未分类' }}）</option>
              </select>
              <span class="small muted" style="line-height: 1.6">选择后先从该资料检索相关片段，再要求模型依据片段出题，降低超纲与编造。</span>
            </div>
            <div class="field">
              <label>题目数量：{{ exerciseForm.count }} 题</label>
              <input v-model.number="exerciseForm.count" type="range" min="1" max="10" step="1" />
            </div>
            <div class="field">
              <label>难度</label>
              <select v-model="exerciseForm.difficulty" class="select">
                <option v-for="(label, key) in DIFFICULTY_LABEL" :key="key" :value="key">{{ label }}</option>
              </select>
            </div>
            <div class="field">
              <label>题型</label>
              <select v-model="exerciseForm.questionType" class="select">
                <option v-for="(label, key) in QUESTION_TYPE_LABEL" :key="key" :value="key">{{ label }}</option>
              </select>
            </div>
            <button class="btn btn-primary btn-block" type="submit" :disabled="exerciseLoading">
              <span v-if="exerciseLoading" class="spinner light"></span>
              {{ exerciseLoading ? 'AI 出题中（约 3~15 秒）…' : '生成练习题' }}
            </button>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3><Icon name="book" :size="16" /> 练习结果</h3>
          <span v-if="exerciseResult" class="small muted">记录 ID：{{ exerciseResult.recordId }}</span>
        </div>
        <div class="card-body">
          <div v-if="exerciseLoading" class="loading-block"><span class="spinner"></span> 正在生成题目，请稍候…</div>
          <EmptyState
            v-else-if="!exerciseResult"
            icon="sparkles"
            title="还没有生成练习题"
            hint="左侧填写知识点，选择数量、难度与题型后点击生成。做完题目记得点「已掌握 / 未掌握」，系统会据此统计薄弱知识点。"
          />
          <ExerciseList v-else :exercises="exerciseResult.exercises" :record-id="exerciseResult.recordId" />
        </div>
      </div>
    </div>

    <!-- D2 知识点总结 -->
    <div v-show="tab === 'summary'" class="split">
      <div class="card">
        <div class="card-head"><h3><Icon name="book" :size="16" /> 生成知识点总结</h3></div>
        <div class="card-body">
          <form class="col" style="gap: 13px" @submit.prevent="generateSummary">
            <div class="field">
              <label>知识点</label>
              <input v-model="summaryPoint" class="input" placeholder="例如：滑动窗口协议" maxlength="50" />
            </div>
            <div class="field">
              <label>参考资料（可选，基于课程资料总结）</label>
              <select v-model="summaryDocId" class="select">
                <option value="">不指定：仅按知识点生成</option>
                <option v-for="doc in readyDocs" :key="doc.docId" :value="doc.docId">{{ doc.fileName }}（{{ doc.course || '未分类' }}）</option>
              </select>
            </div>
            <button class="btn btn-primary btn-block" type="submit" :disabled="summaryLoading">
              <span v-if="summaryLoading" class="spinner light"></span>
              {{ summaryLoading ? 'AI 总结中（约 3~15 秒）…' : '生成总结' }}
            </button>
            <p class="small muted" style="line-height: 1.8">生成结果包含总结正文与核心要点列表，适合考前快速复习。</p>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3><Icon name="doc" :size="16" /> 总结结果</h3>
          <button v-if="summaryResult" class="btn btn-sm" @click="copyText(summaryResult.summary)"><Icon name="copy" :size="14" /> 复制</button>
        </div>
        <div class="card-body">
          <div v-if="summaryLoading" class="loading-block"><span class="spinner"></span> 正在生成总结…</div>
          <EmptyState v-else-if="!summaryResult" icon="book" title="还没有生成总结" hint="输入一个知识点，AI 会生成结构化总结与核心要点。" />
          <div v-else class="col" style="gap: 14px">
            <div v-if="summaryResult.keyPoints?.length" class="row-wrap">
              <span v-for="point in summaryResult.keyPoints" :key="point" class="chip chip-primary">{{ point }}</span>
            </div>
            <MarkdownText :text="summaryResult.summary" />
          </div>
        </div>
      </div>
    </div>

    <!-- D3 学习建议 -->
    <div v-show="tab === 'advice'" class="split">
      <div class="card">
        <div class="card-head"><h3><Icon name="target" :size="16" /> 生成学习建议</h3></div>
        <div class="card-body">
          <form class="col" style="gap: 13px" @submit.prevent="generateAdvice">
            <div class="field">
              <label>薄弱知识点（{{ adviceCount }} / 10）</label>
              <div class="row" style="gap: 8px">
                <input
                  v-model="adviceInput"
                  class="input"
                  placeholder="输入后按 Enter 添加"
                  maxlength="50"
                  @keydown.enter.prevent="addAdvicePoint"
                />
                <button class="btn" type="button" @click="addAdvicePoint"><Icon name="plus" :size="14" /></button>
              </div>
            </div>
            <div v-if="advicePoints.length" class="row-wrap">
              <span v-for="point in advicePoints" :key="point" class="chip chip-purple">
                {{ point }}
                <button type="button" style="margin-left: 2px" @click="removeAdvicePoint(point)"><Icon name="close" :size="11" /></button>
              </span>
            </div>
            <button class="btn btn-block" type="button" :disabled="weakLoading" @click="importWeakPoints">
              <span v-if="weakLoading" class="spinner"></span>
              <Icon v-else name="chart" :size="14" />
              从学习分析导入薄弱点
            </button>
            <button class="btn btn-primary btn-block" type="submit" :disabled="adviceLoading">
              <span v-if="adviceLoading" class="spinner light"></span>
              {{ adviceLoading ? 'AI 规划中（约 3~15 秒）…' : '生成学习建议' }}
            </button>
            <p class="small muted" style="line-height: 1.8">
              薄弱点来自练习题的自评反馈（D6），生成建议后会形成「练习 → 自评 → 建议」的学习闭环。
            </p>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3><Icon name="target" :size="16" /> 建议与学习计划</h3></div>
        <div class="card-body">
          <div v-if="adviceLoading" class="loading-block"><span class="spinner"></span> 正在生成学习建议…</div>
          <EmptyState v-else-if="!adviceResult" icon="target" title="还没有生成学习建议" hint="添加薄弱知识点后生成，AI 会给出综合建议与分阶段学习计划。" />
          <div v-else class="col" style="gap: 16px">
            <MarkdownText :text="adviceResult.advice" />
            <div v-if="adviceResult.plan?.length" class="col" style="gap: 10px">
              <div class="small" style="font-weight: 700; color: var(--text-2)">分阶段学习计划</div>
              <div v-for="item in adviceResult.plan" :key="item.step" class="card card-pad" style="background: #fbfbfe">
                <div class="row" style="gap: 10px; align-items: flex-start">
                  <div class="q-no" style="width: 26px; height: 26px; border-radius: 8px; background: var(--primary-soft); color: var(--primary-600); display: grid; place-items: center; font-weight: 700; font-size: 12.5px">
                    {{ item.step }}
                  </div>
                  <div class="grow">
                    <div class="row" style="justify-content: space-between">
                      <b style="font-size: 14px">{{ item.title }}</b>
                      <span class="chip chip-info">{{ item.estimatedDays }} 天</span>
                    </div>
                    <div class="small muted" style="margin-top: 6px; line-height: 1.75">{{ item.detail }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- D4 生成记录 -->
    <div v-show="tab === 'records'" class="card">
      <div class="card-head">
        <h3><Icon name="clock" :size="16" /> 生成记录（{{ recordsTotal }}）</h3>
        <div class="tabs">
          <button class="tab" :class="{ active: recordsType === '' }" @click="changeRecordsType('')">全部</button>
          <button class="tab" :class="{ active: recordsType === 'exercise' }" @click="changeRecordsType('exercise')">练习题</button>
          <button class="tab" :class="{ active: recordsType === 'summary' }" @click="changeRecordsType('summary')">总结</button>
          <button class="tab" :class="{ active: recordsType === 'advice' }" @click="changeRecordsType('advice')">建议</button>
        </div>
      </div>

      <div v-if="recordsLoading && !records.length" class="loading-block"><span class="spinner"></span> 加载中…</div>
      <EmptyState v-else-if="!records.length" icon="clock" title="暂无生成记录" hint="生成练习题、总结或学习建议后，记录会保存在这里，随时可以回看。" />
      <div v-else class="list">
        <div v-for="record in records" :key="record.recordId" class="list-item" style="cursor: pointer" @click="openRecord(record.recordId)">
          <span class="chip" :class="`chip-${recordType(record.type).tone}`">{{ recordType(record.type).text }}</span>
          <div class="grow" style="min-width: 0">
            <div class="title" style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record.title || '（无标题）' }}</div>
            <div class="desc">生成于 {{ formatDateTime(record.createTime) }} · 记录 ID {{ record.recordId }}</div>
          </div>
          <button class="btn btn-sm"><Icon name="eye" :size="14" /> 查看</button>
        </div>
      </div>
      <PagerBar v-if="recordsTotal > recordsPageSize" :page="recordsPage" :page-size="recordsPageSize" :total="recordsTotal" @update:page="changeRecordsPage" />
    </div>

    <!-- D5 记录详情 -->
    <ModalDialog v-model:open="detailOpen" title="记录详情" width="780px">
      <div v-if="detailLoading" class="loading-block"><span class="spinner"></span> 加载中…</div>
      <div v-else-if="recordDetail" class="col" style="gap: 14px">
        <div class="row" style="gap: 10px">
          <span class="chip" :class="`chip-${recordType(recordDetail.type).tone}`">{{ recordType(recordDetail.type).text }}</span>
          <b>{{ recordDetail.knowledgePoint }}</b>
          <span class="grow"></span>
          <span class="small muted">{{ formatDateTime(recordDetail.createTime) }}</span>
        </div>

        <ExerciseList
          v-if="recordDetail.type === 'exercise'"
          :exercises="recordDetail.content?.exercises || []"
          :record-id="recordDetail.recordId"
        />

        <template v-else-if="recordDetail.type === 'summary'">
          <div v-if="recordDetail.content?.keyPoints?.length" class="row-wrap">
            <span v-for="point in recordDetail.content.keyPoints" :key="point" class="chip chip-primary">{{ point }}</span>
          </div>
          <MarkdownText :text="recordDetail.content?.summary || ''" />
        </template>

        <template v-else>
          <MarkdownText :text="recordDetail.content?.advice || ''" />
          <div v-for="item in recordDetail.content?.plan || []" :key="item.step" class="card card-pad" style="background: #fbfbfe">
            <div class="row" style="justify-content: space-between">
              <b>{{ item.step }}. {{ item.title }}</b>
              <span class="chip chip-info">{{ item.estimatedDays }} 天</span>
            </div>
            <div class="small muted" style="margin-top: 6px; line-height: 1.75">{{ item.detail }}</div>
          </div>
        </template>
      </div>
      <template #footer>
        <button class="btn" @click="detailOpen = false">关闭</button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
input[type='range'] {
  width: 100%;
  accent-color: var(--primary);
}
</style>
