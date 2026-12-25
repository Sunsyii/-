<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import Icon from '../components/Icon.vue'
import { docApi, evalApi } from '../api'
import { toast } from '../utils/toast'
import echarts, { CHART_COLORS } from '../utils/echarts'

const docs = ref([])
const samples = ref([])
const selectedIds = ref([])
const loading = ref(true)
const runningMode = ref('')
const result = ref(null)
const toolsPoint = ref('Cache 映射方式')
const toolsLoading = ref(false)
const toolsResult = ref(null)
const chartEl = ref(null)
let chart = null

const form = reactive({
  question: '',
  expectedDocId: '',
  expectedAnswer: '',
  keywordsText: '',
  answerable: true,
  category: '课程问答'
})

const selectedSamples = computed(() => samples.value.filter((s) => selectedIds.value.includes(s.id)))
const readyDocs = computed(() => docs.value.filter((d) => d.status === 'READY'))
const canRun = computed(() => selectedSamples.value.length > 0 && readyDocs.value.length > 0 && !runningMode.value)

function splitKeywords(text) {
  return String(text || '').split(/[,，、;；\n]/).map((s) => s.trim()).filter(Boolean)
}

async function loadAll() {
  loading.value = true
  try {
    const [docData, sampleData] = await Promise.all([
      docApi.list({ page: 1, pageSize: 50 }),
      evalApi.samples()
    ])
    docs.value = docData?.records || []
    samples.value = sampleData || []
    selectedIds.value = samples.value.map((s) => s.id)
  } catch {
    samples.value = []
  } finally {
    loading.value = false
  }
}

async function addSample() {
  if (!form.question.trim()) { toast.error('请填写评测问题'); return }
  try {
    const item = await evalApi.addSample({
      question: form.question.trim(),
      expectedDocId: form.expectedDocId || null,
      expectedKeywords: splitKeywords(form.keywordsText),
      expectedAnswer: form.expectedAnswer.trim(),
      answerable: form.answerable,
      category: form.category
    })
    samples.value.unshift(item)
    selectedIds.value.unshift(item.id)
    form.question = ''
    form.expectedAnswer = ''
    form.keywordsText = ''
    toast.success('评测样例已加入')
  } catch {
    /* 统一提示 */
  }
}

async function removeSample(sample) {
  try {
    await evalApi.removeSample(sample.id)
    samples.value = samples.value.filter((s) => s.id !== sample.id)
    selectedIds.value = selectedIds.value.filter((id) => id !== sample.id)
    toast.info('样例已删除')
  } catch {
    /* 统一提示 */
  }
}

function toggleAll() {
  selectedIds.value = selectedIds.value.length === samples.value.length ? [] : samples.value.map((s) => s.id)
}

function toggleSelect(id) {
  const index = selectedIds.value.indexOf(id)
  if (index >= 0) selectedIds.value.splice(index, 1)
  else selectedIds.value.push(id)
}

function docName(id) {
  return docs.value.find((doc) => doc.docId === id)?.fileName || (id ? `文档 #${id}` : '未指定（仅按关键词）')
}

function pct(v) {
  const n = Number(v)
  return Number.isFinite(n) ? `${(n * 100).toFixed(1)}%` : '—'
}

function num(v, digits = 3) {
  const n = Number(v)
  return Number.isFinite(n) ? n.toFixed(digits) : '—'
}

function retrievalExperiments() {
  return (result.value?.experiments || []).filter((item) => item.retrieval)
}

function qaExperiment() {
  return (result.value?.experiments || []).find((item) => item.qa)
}

async function renderChart() {
  await nextTick()
  if (!chartEl.value) return
  if (!chart) chart = echarts.init(chartEl.value)
  const rows = retrievalExperiments()
  chart.setOption({
    color: CHART_COLORS,
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, valueFormatter: (v) => `${(Number(v) * 100).toFixed(1)}%` },
    legend: { top: 0, textStyle: { color: '#6b7280', fontSize: 11 } },
    grid: { left: 45, right: 18, top: 34, bottom: 58 },
    xAxis: {
      type: 'category', data: rows.map((row) => row.name),
      axisLabel: { color: '#6b7280', fontSize: 11, interval: 0, width: 100, overflow: 'break' },
      axisLine: { lineStyle: { color: '#e8eaf3' } }, axisTick: { show: false }
    },
    yAxis: { type: 'value', min: 0, max: 1, axisLabel: { color: '#9aa0b5', formatter: (v) => `${Math.round(v * 100)}%` }, splitLine: { lineStyle: { color: '#f1f2f9' } } },
    series: [
      { name: 'Recall@5', type: 'bar', barMaxWidth: 20, data: rows.map((r) => r.retrieval.recallAt5 || 0), itemStyle: { borderRadius: [5, 5, 0, 0] } },
      { name: 'Recall@10', type: 'bar', barMaxWidth: 20, data: rows.map((r) => r.retrieval.recallAt10 || 0), itemStyle: { borderRadius: [5, 5, 0, 0] } },
      { name: 'MRR@10', type: 'bar', barMaxWidth: 20, data: rows.map((r) => r.retrieval.mrrAt10 || 0), itemStyle: { borderRadius: [5, 5, 0, 0] } },
      { name: 'nDCG@10', type: 'bar', barMaxWidth: 20, data: rows.map((r) => r.retrieval.ndcgAt10 || 0), itemStyle: { borderRadius: [5, 5, 0, 0] } }
    ]
  })
  chart.resize()
}

function ablatedExperiments(includeRewrite) {
  const base = { bm25Weight: 1, vectorWeight: 1, exactWeight: 1, useRerank: true, useRewrite: false, useQa: false }
  const list = [
    { name: '仅 BM25', ...base, bm25Weight: 1, vectorWeight: 0, exactWeight: 0, useRerank: false },
    { name: '仅向量', ...base, bm25Weight: 0, vectorWeight: 1, exactWeight: 0, useRerank: false },
    { name: '三路混合（无重排）', ...base, useRerank: false }
  ]
  if (includeRewrite) {
    list.push({ name: '混合 + 重排 + 改写', ...base, useRewrite: true, useRerank: true })
  } else {
    list.push({ name: '混合 + 重排', ...base })
  }
  return list
}

async function run(mode) {
  if (!canRun.value) {
    if (!selectedSamples.value.length) toast.info('请至少勾选一条评测样例')
    else if (!readyDocs.value.length) toast.info('请先上传并解析至少一份资料')
    return
  }
  const includeRewrite = mode === 'retrieval-full'
  runningMode.value = mode === 'qa' ? 'qa' : (includeRewrite ? 'retrieval-full' : 'retrieval')
  try {
    const experiments = mode === 'qa'
      ? [{ name: '完整 RAG 问答', useRewrite: true, useRerank: true, bm25Weight: 1, vectorWeight: 1, exactWeight: 1, useQa: true }]
      : ablatedExperiments(includeRewrite)
    const payload = {
      docIds: readyDocs.value.map((doc) => doc.docId),
      topK: 10,
      samples: selectedSamples.value.map((sample) => ({
        question: sample.question,
        expectedDocId: sample.expectedDocId || null,
        expectedKeywords: sample.expectedKeywords || [],
        expectedAnswer: sample.expectedAnswer || '',
        answerable: sample.answerable !== false,
        category: sample.category || ''
      })),
      experiments
    }
    result.value = await evalApi.run(payload)
    if (mode === 'qa') toast.success('问答评测完成，可在下方查看引用与拒答指标')
    else toast.success('检索消融实验完成')
    await renderChart()
  } catch {
    /* 统一提示 */
  } finally {
    runningMode.value = ''
  }
}

function exportCsv() {
  if (!result.value) return
  const rows = []
  for (const exp of result.value.experiments || []) {
    if (exp.retrieval) {
      rows.push(['检索', exp.name, 'Recall@5', exp.retrieval.recallAt5, 'Recall@10', exp.retrieval.recallAt10, 'MRR@10', exp.retrieval.mrrAt10, 'nDCG@10', exp.retrieval.ndcgAt10, '耗时ms', exp.costMs])
    }
    if (exp.qa) {
      rows.push(['问答', exp.name, '关键词覆盖率', exp.qa.answerAccuracy, '引用准确率', exp.qa.citationPrecision, '句子引用支持率', exp.qa.sentenceSupportRate, '拒答准确率', exp.qa.refusalAccuracy, 'P95延迟ms', exp.qa.p95LatencyMs])
    }
  }
  const header = ['类型', '实验', '指标1', '值1', '指标2', '值2', '指标3', '值3', '指标4', '值4', '指标5', '值5', '指标6', '值6']
  const csv = [header, ...rows].map((row) => row.map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`).join(',')).join('\n')
  const blob = new Blob([`\ufeff${csv}`], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `智学伴-RAG评测-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(a.href)
  toast.success('评测结果已导出为 CSV')
}

async function runTools() {
  const point = toolsPoint.value.trim()
  if (!point) { toast.error('请填写一个知识点'); return }
  toolsLoading.value = true
  try {
    toolsResult.value = await evalApi.tools({ knowledgePoint: point, weakPoints: [point] })
    toast.success('学习工具效果抽检完成')
  } catch {
    /* 统一提示 */
  } finally {
    toolsLoading.value = false
  }
}

function resizeChart() { chart?.resize() }

onMounted(async () => {
  await loadAll()
  window.addEventListener('resize', resizeChart)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  chart?.dispose()
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="card card-pad eval-hero">
      <div class="row" style="justify-content: flex-end; align-items: center; flex-wrap: wrap; gap: 10px">
        <div class="eval-actions">
          <button class="btn" :disabled="!canRun" @click="run('retrieval')">
            <span v-if="runningMode === 'retrieval'" class="spinner"></span><Icon v-else name="play" :size="14" />
            {{ runningMode === 'retrieval' ? '运行中…' : '检索消融实验（快）' }}
          </button>
          <button class="btn" :disabled="!canRun" @click="run('retrieval-full')">
            <span v-if="runningMode === 'retrieval-full'" class="spinner"></span><Icon v-else name="sparkles" :size="14" />
            {{ runningMode === 'retrieval-full' ? '运行中…' : '加入查询改写' }}
          </button>
          <button class="btn btn-primary" :disabled="!canRun" @click="run('qa')">
            <span v-if="runningMode === 'qa'" class="spinner light"></span><Icon v-else name="chat" :size="14" />
            {{ runningMode === 'qa' ? '模型评测中…' : '问答与引用评测（慢）' }}
          </button>
        </div>
      </div>
    </div>

    <div class="grid eval-top" style="align-items: start">
      <div class="card">
        <div class="card-head">
          <h3><Icon name="list" :size="16" /> 课程问答评测集 <span class="chip chip-muted">{{ samples.length }} 条 · 已选 {{ selectedIds.length }}</span></h3>
          <button class="btn btn-sm" :disabled="!samples.length" @click="toggleAll">{{ selectedIds.length === samples.length ? '取消全选' : '全选' }}</button>
        </div>
        <div v-if="loading" class="loading-block"><span class="spinner"></span> 加载评测集…</div>
        <div v-else-if="!samples.length" class="empty" style="padding: 34px 18px">
          <div class="empty-icon"><Icon name="target" :size="22" /></div>
          <p>评测集为空。请在右侧添加“有答案”和“无答案”样例，用来计算召回、引用与拒答指标。</p>
        </div>
        <div v-else class="sample-list">
          <div v-for="sample in samples" :key="sample.id" class="sample-row" :class="{ picked: selectedIds.includes(sample.id) }">
            <input type="checkbox" :checked="selectedIds.includes(sample.id)" @change="toggleSelect(sample.id)" />
            <div class="grow" style="min-width: 0">
              <div class="sample-question">{{ sample.question }}</div>
              <div class="sample-meta">
                <span class="chip" :class="sample.answerable ? 'chip-success' : 'chip-warning'">{{ sample.answerable ? '有答案' : '无答案 / 应拒答' }}</span>
                <span v-if="sample.category" class="chip chip-muted">{{ sample.category }}</span>
                <span class="muted">{{ docName(sample.expectedDocId) }}</span>
              </div>
              <div v-if="sample.expectedKeywords?.length" class="sample-keywords">期望关键词：{{ sample.expectedKeywords.join(' / ') }}</div>
            </div>
            <button class="icon-btn" title="删除样例" @click="removeSample(sample)"><Icon name="trash" :size="13" /></button>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3><Icon name="plus" :size="16" /> 添加评测样例</h3></div>
        <div class="card-body sample-form">
          <label class="field"><span>问题（必填）</span><textarea v-model="form.question" class="textarea" rows="2" maxlength="2000" placeholder="如：Cache 直接映射和组相联映射有何区别？"></textarea></label>
          <div class="form-two">
            <label class="field"><span>期望资料（可选）</span>
              <select v-model="form.expectedDocId" class="select">
                <option value="">不指定，仅按关键词判相关</option>
                <option v-for="doc in readyDocs" :key="doc.docId" :value="doc.docId">{{ doc.fileName }}</option>
              </select>
            </label>
            <label class="field"><span>类别</span><input v-model="form.category" class="input" maxlength="50" placeholder="课程问答 / badcase" /></label>
          </div>
          <label class="field"><span>期望关键词（逗号分隔，可选；用于判定答案覆盖与检索相关性）</span><input v-model="form.keywordsText" class="input" placeholder="直接映射, 全相联, 组相联" /></label>
          <label class="field"><span>参考答案 / 期望回答要点（可选）</span><textarea v-model="form.expectedAnswer" class="textarea" rows="2" maxlength="2000" placeholder="用于补充关键词抽取和评审判定"></textarea></label>
          <div class="row" style="justify-content: space-between; flex-wrap: wrap">
            <label class="switch-label"><input v-model="form.answerable" type="checkbox" /> 该问题在资料中有答案（不勾选 = 无答案拒答样本）</label>
            <button class="btn btn-primary" @click="addSample"><Icon name="plus" :size="14" /> 加入评测集</button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="result" class="col" style="gap: 16px">
      <div class="card">
        <div class="card-head">
          <h3><Icon name="chart" :size="16" /> 评测结果 <span class="small muted" style="font-weight: 400">共 {{ result.sampleCount }} 条样例 · 总耗时 {{ (result.totalCostMs / 1000).toFixed(1) }} s</span></h3>
          <button class="btn btn-sm" @click="exportCsv"><Icon name="download" :size="14" /> 导出 CSV</button>
        </div>

        <template v-if="retrievalExperiments().length">
          <div class="card-body">
            <div ref="chartEl" class="eval-chart"></div>
          </div>
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>实验配置</th><th>Recall@5</th><th>Recall@10</th><th>MRR@10</th><th>nDCG@10</th><th>耗时</th></tr></thead>
              <tbody>
                <tr v-for="exp in retrievalExperiments()" :key="`ret-${exp.name}`">
                  <td><b>{{ exp.name }}</b><div class="small muted">BM25 {{ exp.config.bm25Weight }} · 向量 {{ exp.config.vectorWeight }} · 精确 {{ exp.config.exactWeight }} · 重排 {{ exp.config.useRerank ? '开' : '关' }} · 改写 {{ exp.config.useRewrite ? '开' : '关' }}</div></td>
                  <td>{{ pct(exp.retrieval.recallAt5) }}</td><td>{{ pct(exp.retrieval.recallAt10) }}</td>
                  <td>{{ num(exp.retrieval.mrrAt10) }}</td><td>{{ num(exp.retrieval.ndcgAt10) }}</td>
                  <td class="small muted">{{ (exp.costMs / 1000).toFixed(2) }} s</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="table-note">Recall 越高表示相关片段越容易被召回；MRR / nDCG 同时考虑首次命中的排名。无答案样例不参与检索指标。</div>
        </template>

        <template v-if="qaExperiment()">
          <div class="card-body">
            <div class="grid table-q-a">
              <div class="card stat"><span class="stat-label">答案关键词覆盖率</span><div class="stat-value">{{ pct(qaExperiment().qa.answerAccuracy) }}</div><small class="muted">答案准确率代理指标</small></div>
              <div class="card stat"><span class="stat-label">引用准确率</span><div class="stat-value">{{ pct(qaExperiment().qa.citationPrecision) }}</div><small class="muted">引用是否指向期望资料</small></div>
              <div class="card stat"><span class="stat-label">句子级引用支持率</span><div class="stat-value">{{ pct(qaExperiment().qa.sentenceSupportRate) }}</div><small class="muted">引用句与来源词面重叠 ≥ 阈值</small></div>
              <div class="card stat"><span class="stat-label">拒答准确率</span><div class="stat-value">{{ pct(qaExperiment().qa.refusalAccuracy) }}</div><small class="muted">有答案不拒答 / 无答案应拒答</small></div>
              <div class="card stat"><span class="stat-label">答案忠实度（近似）</span><div class="stat-value">{{ pct(qaExperiment().qa.faithfulness) }}</div><small class="muted">由句子引用支持率近似</small></div>
              <div class="card stat"><span class="stat-label">P95 回答延迟</span><div class="stat-value">{{ (qaExperiment().qa.p95LatencyMs / 1000).toFixed(1) }}<small>s</small></div><small class="muted">单次 RAG 问答</small></div>
            </div>
            <details class="detail-box" open>
              <summary>逐样例问答评测明细（{{ qaExperiment().qa.details.length }} 条）</summary>
              <div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>问题</th><th>应/实拒答</th><th>关键词覆盖</th><th>引用准确</th><th>句级支持</th><th>延迟</th></tr></thead>
                  <tbody>
                    <tr v-for="(row, index) in qaExperiment().qa.details" :key="index">
                      <td><div class="qa-question">{{ row.question }}</div><div v-if="row.error" class="small" style="color: var(--danger)">{{ row.error }}</div></td>
                      <td>{{ row.answerable ? '有答案' : '无答案' }} / {{ row.refused ? '拒答' : '作答' }} <span :class="row.refusalCorrect ? 'ok-text' : 'bad-text'">{{ row.refusalCorrect ? '✓' : '✗' }}</span></td>
                      <td>{{ pct(row.keywordCoverage) }}</td><td>{{ pct(row.citationPrecision) }}</td><td>{{ pct(row.sentenceSupportRate) }}</td>
                      <td class="small muted">{{ (row.latencyMs / 1000).toFixed(1) }} s</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div class="table-note">“忠实度”采用无额外评判模型的轻量近似：回答引用句与来源片段的词面重叠；若需严谨的 LLM-as-Judge，可在实验记录中继续完善。无答案样本不参与答案覆盖与引用支持率的分母。</div>
            </details>
          </div>
        </template>
      </div>
    </div>

    <div v-else class="card card-pad eval-tip">
      <div class="row" style="align-items: flex-start; gap: 10px">
        <Icon name="info" :size="17" style="color: var(--primary-600); flex: none; margin-top: 2px" />
        <div class="small" style="line-height: 1.85; color: var(--text-2)">
          <b>推荐做法：</b>先运行「检索消融实验（快）」，检查 BM25、向量、混合、重排四组配置的 Recall@10 / MRR 差异；再运行「问答与引用评测（慢）」计算引用准确率、句子支持率与拒答准确率。评测结果支持导出 CSV 和图表，便于整理对比分析与实验报告。
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <h3><Icon name="sparkles" :size="16" /> 学习工具效果抽检 <span class="small muted" style="font-weight: 400">出题 / 总结 / 建议</span></h3>
        <div class="row" style="gap: 7px">
          <input v-model="toolsPoint" class="input" style="width: 200px; padding: 6px 9px; font-size: 12px" maxlength="50" placeholder="知识点，如 Cache 映射方式" />
          <button class="btn btn-sm btn-primary" :disabled="toolsLoading" @click="runTools">
            <span v-if="toolsLoading" class="spinner light"></span><Icon v-else name="play" :size="13" />
            {{ toolsLoading ? '生成并抽检中…' : '运行学习工具抽检' }}
          </button>
        </div>
      </div>
      <div v-if="!toolsResult" class="card-body small muted" style="line-height: 1.8">
        会真实调用三次生成能力：出 3 道混合题、生成知识点总结、为薄弱点生成学习计划，然后检查题目结构、选项数量、解析完整度、总结长度与关键要点、计划阶段数等指标。该指标是自动预检，不替代教师人工评分。
      </div>
      <div v-else class="card-body">
        <div class="tools-grid">
          <div class="tool-card" :class="{ pass: toolsResult.exercise?.passed }">
            <div class="tool-head"><b>练习题</b><span class="chip" :class="toolsResult.exercise?.passed ? 'chip-success' : 'chip-danger'">{{ toolsResult.exercise?.passed ? '结构通过' : '需检查' }}</span></div>
            <div class="tool-metric"><b>{{ pct(toolsResult.exercise?.structuralCompliance) }}</b><span>结构合规率</span></div>
            <div class="tool-sub">共 {{ toolsResult.exercise?.total }} 题 · 选择题 {{ toolsResult.exercise?.choiceCount }} · 简答题 {{ toolsResult.exercise?.shortAnswerCount }}</div>
            <div class="tool-sub">知识点关键词覆盖：{{ pct(toolsResult.exercise?.keywordCoverage) }}</div>
          </div>
          <div class="tool-card" :class="{ pass: toolsResult.summary?.passed }">
            <div class="tool-head"><b>知识点总结</b><span class="chip" :class="toolsResult.summary?.passed ? 'chip-success' : 'chip-danger'">{{ toolsResult.summary?.passed ? '结构通过' : '需检查' }}</span></div>
            <div class="tool-metric"><b>{{ toolsResult.summary?.charCount ?? 0 }}</b><span>正文字符数</span></div>
            <div class="tool-sub">核心要点 {{ toolsResult.summary?.keyPointCount ?? 0 }} 条 · {{ toolsResult.summary?.hasStructure ? '含结构化标题/列表' : '未检出结构化标题' }}</div>
            <div class="tool-sub">通过条件：正文 ≥ 200 字且要点 ≥ 3 条</div>
          </div>
          <div class="tool-card" :class="{ pass: toolsResult.advice?.passed }">
            <div class="tool-head"><b>学习建议与计划</b><span class="chip" :class="toolsResult.advice?.passed ? 'chip-success' : 'chip-danger'">{{ toolsResult.advice?.passed ? '结构通过' : '需检查' }}</span></div>
            <div class="tool-metric"><b>{{ toolsResult.advice?.planCount ?? 0 }}</b><span>计划阶段数</span></div>
            <div class="tool-sub">预计总天数 {{ toolsResult.advice?.totalDays ?? 0 }} 天 · 建议正文 {{ toolsResult.advice?.textCharCount ?? 0 }} 字</div>
            <div class="tool-sub">通过条件：3~6 个阶段，阶段标题/详情完整、每阶段 1~14 天</div>
          </div>
        </div>
        <div class="small muted" style="margin-top: 10px; line-height: 1.7">本次抽检耗时 {{ ((toolsResult.costMs || 0) / 1000).toFixed(1) }} s。建议再结合人工评分（准确率、教学性、可读性）形成完整的学习工具质量评测。</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.eval-hero { background: linear-gradient(135deg, #ffffff 0%, #f9f7ff 65%, #f3f6ff 100%); }
.eyebrow { display: inline-flex; align-items: center; gap: 6px; color: var(--primary-600); font-size: 11.5px; font-weight: 750; letter-spacing: .06em; }
.eval-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.eval-top { grid-template-columns: 1.15fr 0.85fr; }
.sample-list { max-height: 440px; overflow: auto; }
.sample-row { display: flex; align-items: flex-start; gap: 9px; padding: 11px 16px; border-bottom: 1px solid var(--line); }
.sample-row:last-child { border-bottom: none; }
.sample-row.picked { background: #fbfbff; }
.sample-row input[type='checkbox'] { margin-top: 3px; accent-color: var(--primary); }
.sample-question { font-size: 12.8px; font-weight: 600; color: var(--text-2); line-height: 1.6; }
.sample-meta { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; margin-top: 5px; font-size: 11px; }
.sample-keywords { margin-top: 4px; color: var(--text-3); font-size: 11px; }
.sample-form { display: flex; flex-direction: column; gap: 10px; }
.sample-form .field { gap: 5px; font-size: 12px; color: var(--text-2); }
.sample-form .field > span { font-size: 12px; font-weight: 600; color: var(--text-2); }
.form-two { display: grid; grid-template-columns: 1.25fr 0.75fr; gap: 9px; }
.switch-label { display: inline-flex; align-items: center; gap: 5px; font-size: 11.8px; color: var(--text-2); cursor: pointer; }
.switch-label input { accent-color: var(--primary); }
.eval-chart { width: 100%; height: 290px; }
.table-wrap { overflow-x: auto; }
.data-table { width: 100%; border-collapse: collapse; font-size: 12.2px; }
.data-table th { text-align: left; font-size: 11px; font-weight: 700; color: var(--text-3); padding: 9px 16px; background: #fbfbfe; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); white-space: nowrap; }
.data-table td { padding: 10px 16px; border-bottom: 1px solid var(--line); vertical-align: top; color: var(--text-2); }
.data-table tr:last-child td { border-bottom: 0; }
.table-note { padding: 10px 16px 14px; color: var(--text-3); font-size: 11px; line-height: 1.65; }
.table-q-a { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.table-q-a .stat { padding: 13px 14px; gap: 5px; box-shadow: none; }
.table-q-a .stat-value { font-size: 22px; }
.detail-box { margin: 0 16px 16px; border: 1px solid var(--line); border-radius: 11px; overflow: hidden; }
.detail-box summary { font-size: 12px; font-weight: 650; padding: 10px 12px; color: var(--primary-600); cursor: pointer; background: #fbfbff; }
.qa-question { max-width: 370px; line-height: 1.5; }
.ok-text { color: #15815a; font-weight: 700; }
.bad-text { color: var(--danger); font-weight: 700; }
.eval-tip { background: #fbfbff; }
.tools-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 11px; }
.tool-card { border: 1px solid var(--line); border-radius: 12px; padding: 12px 13px; background: #fbfbfe; }
.tool-card.pass { border-color: #cde9dc; background: #fbfffd; }
.tool-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 9px; }
.tool-head b { font-size: 13px; color: var(--text-2); }
.tool-metric { display: flex; align-items: baseline; gap: 7px; }
.tool-metric b { font-size: 23px; color: var(--text-1); line-height: 1.2; }
.tool-metric span { font-size: 11.5px; color: var(--text-3); }
.tool-sub { margin-top: 5px; font-size: 11.4px; color: var(--text-3); line-height: 1.55; }
@media (max-width: 1100px) { .eval-top { grid-template-columns: 1fr; } .table-q-a { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 680px) { .form-two { grid-template-columns: 1fr; } .table-q-a { grid-template-columns: 1fr; } .tools-grid { grid-template-columns: 1fr; } }
</style>
