<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import EmptyState from '../components/EmptyState.vue'
import PagerBar from '../components/PagerBar.vue'
import echarts, { CHART_COLORS } from '../utils/echarts'
import { analyticsApi } from '../api'
import { toast } from '../utils/toast'
import { formatDateTime, percentText, recordType } from '../utils/format'

const router = useRouter()

/* ---- E1 总览 ---- */
const overview = ref(null)
const overviewLoading = ref(true)

const statCards = computed(() => {
  const data = overview.value || {}
  return [
    { label: '提问总数', value: data.totalQuestions ?? 0, icon: 'chat', unit: '次' },
    { label: '会话总数', value: data.totalSessions ?? 0, icon: 'book', unit: '个' },
    { label: '可用资料', value: data.totalDocs ?? 0, icon: 'doc', unit: '份' },
    { label: '练习题', value: data.totalExercises ?? 0, icon: 'sparkles', unit: '道' },
    { label: '活跃天数', value: data.activeDays ?? 0, icon: 'clock', unit: '天' },
    { label: '首次使用', value: data.firstUseDate || '—', icon: 'target', unit: '' }
  ]
})

/* ---- E2 趋势 ---- */
const trendDays = ref(30)
const trendItems = ref([])
const trendLoading = ref(false)
const trendEl = ref(null)
let trendChart = null

/* ---- E3 高频知识点 ---- */
const kpTop = ref(10)
const knowledge = ref([])
const kpLoading = ref(false)
const kpEl = ref(null)
let kpChart = null

/* ---- E4 薄弱知识点 ---- */
const weakPoints = ref([])
const weakLoading = ref(true)
const weakSelected = ref([])

/* ---- E5 学习记录 ---- */
const records = ref([])
const recordsTotal = ref(0)
const recordsPage = ref(1)
const recordsPageSize = 8
const recordsFilter = ref('')
const recordsLoading = ref(false)

const RECORD_FILTERS = [
  { key: '', label: '全部' },
  { key: 'question', label: '智能问答' },
  { key: 'doc_qa', label: '资料增强' },
  { key: 'exercise', label: '练习题' },
  { key: 'summary', label: '总结' },
  { key: 'advice', label: '建议' }
]

async function loadOverview() {
  overviewLoading.value = true
  try {
    overview.value = await analyticsApi.overview()
  } finally {
    overviewLoading.value = false
  }
}

async function loadTrend() {
  trendLoading.value = true
  try {
    const data = await analyticsApi.trend(trendDays.value)
    trendItems.value = data?.items || []
    await nextTick()
    renderTrend()
  } finally {
    trendLoading.value = false
  }
}

function renderTrend() {
  if (!trendEl.value) return
  // 容器必须有真实尺寸才能初始化，否则 ECharts 会把宽度塌陷成 100px
  if (!trendChart) {
    if (!trendEl.value.clientWidth) return
    trendChart = echarts.init(trendEl.value)
  }
  const dates = trendItems.value.map((item) => String(item.date || '').slice(5))
  const counts = trendItems.value.map((item) => Number(item.questionCount) || 0)
  trendChart.setOption({
    grid: { left: 42, right: 18, top: 26, bottom: 34 },
    tooltip: { trigger: 'axis', formatter: (params) => `${params[0].axisValue}<br/>提问 ${params[0].data} 次` },
    xAxis: {
      type: 'category',
      data: dates,
      boundaryGap: false,
      axisLine: { lineStyle: { color: '#e8eaf3' } },
      axisLabel: { color: '#9aa0b5', fontSize: 11, interval: dates.length > 20 ? 4 : 1 },
      axisTick: { show: false }
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: '#f1f2f9' } },
      axisLabel: { color: '#9aa0b5', fontSize: 11 }
    },
    series: [
      {
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        showSymbol: dates.length <= 31,
        data: counts,
        itemStyle: { color: CHART_COLORS[0] },
        lineStyle: { width: 3, color: CHART_COLORS[0] },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(99, 102, 241, 0.28)' },
            { offset: 1, color: 'rgba(99, 102, 241, 0.02)' }
          ])
        }
      }
    ]
  })
  trendChart.resize()
}

async function loadKnowledge() {
  kpLoading.value = true
  try {
    knowledge.value = await analyticsApi.knowledgePoints(kpTop.value)
    await nextTick()
    renderKnowledge()
  } finally {
    kpLoading.value = false
  }
}

function renderKnowledge() {
  if (!kpEl.value) return
  if (!kpChart) {
    if (!kpEl.value.clientWidth) return
    kpChart = echarts.init(kpEl.value)
  }
  const items = [...knowledge.value].reverse()
  kpChart.setOption({
    grid: { left: 8, right: 34, top: 12, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => `${params[0].name}<br/>出现 ${params[0].data} 次`
    },
    xAxis: { type: 'value', splitLine: { lineStyle: { color: '#f1f2f9' } }, axisLabel: { color: '#9aa0b5', fontSize: 11 } },
    yAxis: {
      type: 'category',
      data: items.map((item) => item.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#5b6178', fontSize: 11.5, width: 110, overflow: 'truncate' }
    },
    series: [
      {
        type: 'bar',
        data: items.map((item) => Number(item.count) || 0),
        barWidth: 14,
        itemStyle: {
          borderRadius: [0, 7, 7, 0],
          color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
            { offset: 0, color: '#a5b4fc' },
            { offset: 1, color: '#6366f1' }
          ])
        },
        label: { show: true, position: 'right', color: '#9aa0b5', fontSize: 11 }
      }
    ]
  })
  kpChart.resize()
}

async function loadWeakPoints() {
  weakLoading.value = true
  try {
    weakPoints.value = await analyticsApi.weakPoints()
    weakSelected.value = weakSelected.value.filter((name) => weakPoints.value.some((item) => item.name === name))
  } finally {
    weakLoading.value = false
  }
}

function toggleWeak(name) {
  const index = weakSelected.value.indexOf(name)
  if (index > -1) weakSelected.value.splice(index, 1)
  else weakSelected.value.push(name)
}

function generateAdvice() {
  if (!weakSelected.value.length) {
    toast.info('请先勾选需要改进的知识点')
    return
  }
  router.push({ name: 'generate', query: { tab: 'advice', points: weakSelected.value.join(',') } })
}

async function loadRecords() {
  recordsLoading.value = true
  try {
    const data = await analyticsApi.records({
      type: recordsFilter.value || undefined,
      page: recordsPage.value,
      pageSize: recordsPageSize
    })
    records.value = data?.records || []
    recordsTotal.value = data?.total || 0
  } finally {
    recordsLoading.value = false
  }
}

function changeFilter(type) {
  recordsFilter.value = type
  recordsPage.value = 1
  loadRecords()
}

function changePage(next) {
  recordsPage.value = next
  loadRecords()
}

function openRecord(record) {
  if (record.recordType === 'question' || record.recordType === 'doc_qa') {
    router.push({ name: 'chat', query: { session: record.refId } })
  } else {
    router.push({ name: 'generate', query: { tab: 'records', record: record.refId } })
  }
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]))
}

async function fetchAllRecords() {
  const all = []
  let page = 1
  while (page <= 20) {
    const data = await analyticsApi.records({ page, pageSize: 50 })
    const rows = data?.records || []
    all.push(...rows)
    if (all.length >= (data?.total || 0) || rows.length < 50) break
    page += 1
  }
  return all
}

function buildRecordReport(rows) {
  const user = JSON.parse(localStorage.getItem('studymate.auth') || '{}')?.user || {}
  const now = new Date().toLocaleString('zh-CN', { hour12: false })
  const list = rows.map((row) => `
    <tr>
      <td>${escapeHtml(formatDateTime(row.createTime))}</td>
      <td>${escapeHtml(recordType(row.recordType).text)}</td>
      <td>${escapeHtml(row.title || '无标题')}</td>
      <td>${escapeHtml(row.brief || '')}</td>
    </tr>`).join('')
  return `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>智学伴学习记录</title>
    <style>
      body{font-family:"Microsoft YaHei","SimSun",sans-serif;color:#222;margin:32px;line-height:1.7}
      h1{font-size:22px;margin:0 0 4px;color:#3f3bb5}.meta{color:#777;font-size:12px;margin-bottom:20px}
      table{width:100%;border-collapse:collapse;font-size:12px}th,td{border:1px solid #cfd4e6;padding:7px 8px;text-align:left;vertical-align:top}
      th{background:#eef0ff;color:#3f3bb5}tr:nth-child(even) td{background:#fafbff}
      .foot{margin-top:20px;color:#888;font-size:11px}
      @media print{body{margin:12mm}button{display:none}}
    </style></head><body>
    <h1>智学伴 · 学习记录</h1>
    <div class="meta">学生：${escapeHtml(user.nickname || user.username || '同学')} ｜ 导出时间：${escapeHtml(now)} ｜ 共 ${rows.length} 条记录</div>
    <table><thead><tr><th style="width:140px">时间</th><th style="width:84px">类型</th><th style="width:180px">标题</th><th>摘要</th></tr></thead>
    <tbody>${list || '<tr><td colspan="4">暂无学习记录</td></tr>'}</tbody></table>
    <div class="foot">说明：本文件由智学伴学习分析页导出；学习记录来自通用问答、资料增强问答、练习、总结与学习建议等学习活动。</div>
    </body></html>`
}

async function exportRecords(format) {
  let printWindow = null
  if (format === 'pdf') {
    printWindow = window.open('', '_blank')
    if (!printWindow) {
      toast.error('浏览器阻止了打印窗口，请允许弹出窗口后重试')
      return
    }
  }
  try {
    const rows = await fetchAllRecords()
    const html = buildRecordReport(rows)
    if (format === 'word') {
      const blob = new Blob(['\ufeff', html], { type: 'application/msword;charset=utf-8' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `智学伴-学习记录-${new Date().toISOString().slice(0, 10)}.doc`
      a.click()
      URL.revokeObjectURL(a.href)
      toast.success('学习记录已导出为 Word 文档')
    } else {
      printWindow.document.open()
      printWindow.document.write(html)
      printWindow.document.close()
      setTimeout(() => printWindow.focus() && printWindow.print(), 300)
      toast.info('已打开打印视图，可在打印对话框选择“另存为 PDF”')
    }
  } catch (error) {
    if (printWindow) printWindow.close()
    toast.error(error?.message || '导出失败，请稍后重试')
  }
}

function resizeCharts() {
  trendChart?.resize()
  kpChart?.resize()
}

watch(trendDays, loadTrend)
watch(kpTop, loadKnowledge)

onMounted(() => {
  loadOverview()
  loadTrend()
  loadKnowledge()
  loadWeakPoints()
  loadRecords()
  window.addEventListener('resize', resizeCharts)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeCharts)
  trendChart?.dispose()
  kpChart?.dispose()
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <!-- E1 学习数据总览 -->
    <div v-if="overviewLoading" class="grid grid-6">
      <div v-for="index in 6" :key="index" class="card stat">
        <div class="skeleton" style="width: 60px; height: 12px"></div>
        <div class="skeleton" style="width: 90px; height: 26px"></div>
      </div>
    </div>
    <div v-else class="grid grid-6">
      <div v-for="card in statCards" :key="card.label" class="card stat">
        <div class="space-between">
          <span class="stat-label">{{ card.label }}</span>
          <span class="stat-icon"><Icon :name="card.icon" :size="16" /></span>
        </div>
        <div class="stat-value">
          {{ card.value }}<small v-if="card.unit">{{ card.unit }}</small>
        </div>
      </div>
    </div>

    <div class="split-hero">
      <!-- E2 提问趋势 -->
      <div class="card">
        <div class="card-head">
          <h3><Icon name="chart" :size="16" /> 提问趋势</h3>
          <div class="tabs">
            <button v-for="days in [7, 30, 90]" :key="days" class="tab" :class="{ active: trendDays === days }" @click="trendDays = days">
              近 {{ days }} 天
            </button>
          </div>
        </div>
        <div class="card-body">
          <div v-if="trendLoading && !trendItems.length" class="loading-block"><span class="spinner"></span> 加载趋势…</div>
          <EmptyState v-else-if="!trendItems.length" icon="chart" title="暂无趋势数据" hint="去智能问答页提几个问题，这里就会画出你的学习曲线。" />
          <div v-show="trendItems.length" ref="trendEl" class="chart"></div>
        </div>
      </div>

      <!-- E3 高频知识点 -->
      <div class="card">
        <div class="card-head">
          <h3><Icon name="target" :size="16" /> 高频知识点</h3>
          <select v-model.number="kpTop" class="select" style="width: 112px; padding: 6px 10px">
            <option :value="10">Top 10</option>
            <option :value="20">Top 20</option>
            <option :value="30">Top 30</option>
            <option :value="50">Top 50</option>
          </select>
        </div>
        <div class="card-body">
          <div v-if="kpLoading && !knowledge.length" class="loading-block"><span class="spinner"></span> 加载知识点…</div>
          <EmptyState
            v-else-if="!knowledge.length"
            icon="target"
            title="暂无知识点数据"
            hint="提问后系统会自动抽取知识点（最多 5 个/次），积累几次对话后这里会显示统计。"
          />
          <div
            v-show="knowledge.length"
            ref="kpEl"
            :style="{ height: `${Math.max(260, Math.min(knowledge.length, 15) * 30 + 40)}px`, width: '100%' }"
          ></div>
        </div>
      </div>
    </div>

    <div class="split-hero reverse">
      <!-- E4 薄弱知识点 -->
      <div class="card">
        <div class="card-head">
          <h3><Icon name="alert" :size="16" /> 薄弱知识点</h3>
          <button class="btn btn-sm btn-primary" :disabled="!weakSelected.length" @click="generateAdvice">
            <Icon name="sparkles" :size="14" /> 生成学习建议（{{ weakSelected.length }}）
          </button>
        </div>
        <div class="card-body">
          <div v-if="weakLoading" class="loading-block"><span class="spinner"></span> 加载中…</div>
          <EmptyState
            v-else-if="!weakPoints.length"
            icon="alert"
            title="暂无薄弱点数据"
            hint="先去做几道练习题吧：在「学习工具 → 练习题」里生成题目并标记「已掌握 / 未掌握」，这里就会统计出掌握率最低的知识点。"
          >
            <router-link class="btn btn-primary" :to="{ name: 'generate', query: { tab: 'exercise' } }">去生成练习题</router-link>
          </EmptyState>
          <div v-else>
            <div v-for="item in weakPoints" :key="item.name" class="weak-row" style="cursor: pointer" @click="toggleWeak(item.name)">
              <div class="weak-head">
                <div class="row" style="gap: 8px">
                  <input type="checkbox" style="width: 15px; height: 15px; accent-color: var(--primary)" :checked="weakSelected.includes(item.name)" @click.stop="toggleWeak(item.name)" />
                  <span class="name">{{ item.name }}</span>
                </div>
                <span class="small muted">
                  掌握 {{ item.masteredCount }} / {{ item.totalCount }} · 掌握率 {{ percentText(item.masteryRate) }}
                </span>
              </div>
              <div class="progress">
                <span
                  :style="{
                    width: `${Math.max(2, Math.min(100, Number(item.masteryRate) || 0))}%`,
                    background: Number(item.masteryRate) >= 60 ? 'linear-gradient(90deg,#34d399,#10b981)' : 'linear-gradient(90deg,#fbbf24,#ef4444)'
                  }"
                ></span>
              </div>
            </div>
            <div class="small muted" style="margin-top: 12px">勾选知识点 → 一键生成针对性学习建议与分阶段计划。</div>
          </div>
        </div>
      </div>

      <!-- E5 个人学习记录流水 -->
      <div class="card">
        <div class="card-head">
          <h3><Icon name="clock" :size="16" /> 学习记录流水（{{ recordsTotal }}）</h3>
          <div class="tabs">
            <button
              v-for="item in RECORD_FILTERS"
              :key="item.key"
              class="tab"
              :class="{ active: recordsFilter === item.key }"
              @click="changeFilter(item.key)"
            >
              {{ item.label }}
            </button>
          </div>
        </div>
        <div class="export-bar">
          <span class="small muted"><Icon name="download" :size="13" /> 导出学习记录，便于整理学习报告与复习材料</span>
          <div class="row" style="gap: 6px">
            <button class="btn btn-sm" @click="exportRecords('word')"><Icon name="download" :size="13" /> Word</button>
            <button class="btn btn-sm" @click="exportRecords('pdf')"><Icon name="doc" :size="13" /> 打印 / 另存 PDF</button>
          </div>
        </div>
        <div v-if="recordsLoading && !records.length" class="loading-block"><span class="spinner"></span> 加载中…</div>
        <EmptyState v-else-if="!records.length" icon="clock" title="暂无学习记录" hint="提问、上传资料、生成内容都会在这里留下记录。" />
        <div v-else class="list">
          <div v-for="record in records" :key="`${record.recordType}-${record.refId}-${record.createTime}`" class="list-item" style="cursor: pointer" @click="openRecord(record)">
            <span class="chip" :class="`chip-${recordType(record.recordType).tone}`">{{ recordType(record.recordType).text }}</span>
            <div class="grow" style="min-width: 0">
              <div class="title" style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record.title || '（无标题）' }}</div>
              <div class="desc" style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap">{{ record.brief || '—' }}</div>
            </div>
            <span class="small muted" style="white-space: nowrap">{{ formatDateTime(record.createTime) }}</span>
            <Icon name="right" :size="15" />
          </div>
        </div>
        <PagerBar v-if="recordsTotal > recordsPageSize" :page="recordsPage" :page-size="recordsPageSize" :total="recordsTotal" @update:page="changePage" />
      </div>
    </div>
  </div>
</template>

<style scoped>
.export-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; padding: 9px 16px; border-bottom: 1px dashed var(--line); background: #fcfcff; }
.export-bar > span { display: inline-flex; align-items: center; gap: 5px; }
</style>
