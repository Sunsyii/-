<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import Icon from '../components/Icon.vue'
import ChunkPreviewPanel from '../components/ChunkPreviewPanel.vue'
import { docApi, ragApi } from '../api'
import { toast } from '../utils/toast'

const docs = ref([])
const docsLoading = ref(false)
const running = ref(false)
const result = ref(null)
const expanded = ref(-1)
const samples = ref([])
const sampleName = ref('')
const showChunks = ref(false)
const chunkDocId = ref(null)

const form = reactive({
  query: '',
  docIds: [],
  topK: 6,
  useRewrite: true,
  useRerank: true,
  rrfK: 60,
  bm25Weight: 1,
  vectorWeight: 1,
  exactWeight: 1,
  chunkStrategy: 'stored',
  chunkSize: 700,
  chunkOverlap: 120
})

const readyDocs = computed(() => docs.value.filter((doc) => doc.status === 'READY'))
const selectedDocs = computed(() => docs.value.filter((doc) => form.docIds.includes(doc.docId)))
const canRun = computed(() => form.query.trim().length > 0 && form.docIds.length > 0 && !running.value)
const previewDoc = computed(() => docs.value.find((doc) => doc.docId === chunkDocId.value))

function fmt(value, digits = 3) {
  const n = Number(value)
  return Number.isFinite(n) ? n.toFixed(digits) : '0.000'
}

function toggleDoc(id) {
  const index = form.docIds.indexOf(id)
  if (index >= 0) form.docIds.splice(index, 1)
  else if (form.docIds.length < 5) form.docIds.push(id)
  else toast.info('调试台一次最多选择 5 篇资料')
}

function applyPreset(name) {
  if (name === 'bm25') {
    Object.assign(form, { bm25Weight: 1, vectorWeight: 0, exactWeight: 0, useRerank: false, useRewrite: false })
  } else if (name === 'vector') {
    Object.assign(form, { bm25Weight: 0, vectorWeight: 1, exactWeight: 0, useRerank: false, useRewrite: false })
  } else if (name === 'hybrid') {
    Object.assign(form, { bm25Weight: 1, vectorWeight: 1, exactWeight: 1, useRerank: true, useRewrite: false })
  } else {
    Object.assign(form, { bm25Weight: 1, vectorWeight: 1, exactWeight: 1, useRerank: true, useRewrite: true })
  }
  toast.info(`已切换实验预设：${name === 'bm25' ? '仅 BM25' : name === 'vector' ? '仅向量' : name === 'hybrid' ? '混合检索' : '完整 RAG'}`)
}

function currentConfig() {
  return {
    topK: Number(form.topK) || 6,
    useRewrite: form.useRewrite,
    useRerank: form.useRerank,
    rrfK: Number(form.rrfK) || 60,
    bm25Weight: Number(form.bm25Weight),
    vectorWeight: Number(form.vectorWeight),
    exactWeight: Number(form.exactWeight),
    chunkStrategy: form.chunkStrategy,
    chunkSize: Number(form.chunkSize) || 700,
    chunkOverlap: Number(form.chunkOverlap) || 0
  }
}

function validateParams() {
  if (!form.query.trim()) { toast.error('请输入调试查询'); return false }
  if (!form.docIds.length) { toast.error('请至少选择一篇可用于检索的资料'); return false }
  if (Number(form.chunkOverlap) >= Number(form.chunkSize)) { toast.error('分块重叠必须小于分块长度'); return false }
  return true
}

async function runDebug() {
  if (!validateParams()) return
  running.value = true
  expanded.value = -1
  try {
    result.value = await ragApi.debug({ query: form.query.trim(), docIds: [...form.docIds], ...currentConfig() })
    if (!result.value?.results?.length) toast.info('没有命中切片，可切换为更宽松的检索配置再试')
  } catch {
    /* 统一提示 */
  } finally {
    running.value = false
  }
}

async function loadDocs() {
  docsLoading.value = true
  try {
    const data = await docApi.list({ page: 1, pageSize: 50 })
    docs.value = (data?.records || []).filter((doc) => doc.status === 'READY')
    if (!form.docIds.length && readyDocs.value.length) {
      form.docIds = [readyDocs.value[0].docId]
      chunkDocId.value = readyDocs.value[0].docId
    }
  } catch {
    docs.value = []
  } finally {
    docsLoading.value = false
  }
}

async function loadSamples() {
  try {
    samples.value = await ragApi.samples()
  } catch {
    samples.value = []
  }
}

async function saveSample() {
  if (!form.query.trim()) { toast.error('请先输入查询语句'); return }
  const name = sampleName.value.trim() || form.query.trim().slice(0, 30)
  try {
    const data = await ragApi.addSample({
      name,
      query: form.query.trim(),
      docIds: [...form.docIds],
      config: currentConfig()
    })
    samples.value.unshift(data)
    sampleName.value = ''
    toast.success('样本查询已保存')
  } catch {
    /* 统一提示 */
  }
}

function applySample(sample) {
  form.query = sample.query
  form.docIds = (sample.docIds || []).filter((id) => readyDocs.value.some((doc) => doc.docId === id)).slice(0, 5)
  const cfg = sample.config || {}
  for (const key of ['topK', 'useRewrite', 'useRerank', 'rrfK', 'bm25Weight', 'vectorWeight', 'exactWeight', 'chunkStrategy', 'chunkSize', 'chunkOverlap']) {
    if (cfg[key] !== undefined) form[key] = cfg[key]
  }
  result.value = null
  toast.info('已载入样本配置')
}

async function removeSample(sample) {
  try {
    await ragApi.removeSample(sample.id)
    samples.value = samples.value.filter((item) => item.id !== sample.id)
    toast.info('样本已删除')
  } catch {
    /* 统一提示 */
  }
}

function openChunks(docId) {
  chunkDocId.value = docId
  showChunks.value = true
  setTimeout(() => document.getElementById('chunk-preview-anchor')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 60)
}

const channelColumns = computed(() => {
  const rows = result.value?.results || []
  const build = (key, label) => ({
    label,
    items: [...rows].filter((row) => Number(row[key]) > 0).sort((a, b) => Number(b[key]) - Number(a[key])).slice(0, 3)
  })
  return [
    build('bm25', 'BM25 稀疏'),
    build('vector', '向量余弦'),
    build('exact', '知识点 / 标题'),
    build('finalScore', '融合结果')
  ]
})

const intentText = computed(() => result.value?.queryAnalysis?.intent || '—')
const rewrittenText = computed(() => result.value?.queryAnalysis?.rewrittenQuery || '')

onMounted(async () => {
  await Promise.all([loadDocs(), loadSamples()])
  if (!form.query) form.query = '请比较 Cache 直接映射与组相联映射的差异'
})
</script>

<template>
  <div class="col" style="gap: 16px">
    <div class="card card-pad debug-hero">
      <div class="hero-head">
        <button class="btn btn-sm" @click="form.docIds = []; showChunks = false"><Icon name="refresh" :size="14" /> 重置</button>
      </div>

      <div class="field" style="margin-top: 14px">
        <label>调试查询</label>
        <textarea
          v-model="form.query"
          class="textarea"
          rows="2"
          maxlength="2000"
          placeholder="输入一个课程问题，例如：Cache 直接映射和组相联映射有什么区别？"
        ></textarea>
      </div>

      <div class="field" style="margin-top: 12px">
        <label>检索范围（{{ form.docIds.length }} / 5 篇已选）</label>
        <div v-if="docsLoading" class="loading-block" style="padding: 12px"><span class="spinner"></span> 加载资料…</div>
        <div v-else-if="!readyDocs.length" class="answer-box">暂无可用资料，请先到「我的资料库」上传并等待解析完成。</div>
        <div v-else class="doc-pick-grid">
          <button
            v-for="doc in readyDocs"
            :key="doc.docId"
            type="button"
            class="doc-pick"
            :class="{ on: form.docIds.includes(doc.docId) }"
            @click="toggleDoc(doc.docId)"
          >
            <span class="doc-check"><Icon v-if="form.docIds.includes(doc.docId)" name="check" :size="12" /></span>
            <span class="doc-pick-text">
              <span class="doc-pick-name">{{ doc.fileName }}</span>
              <span class="doc-pick-meta">{{ doc.course || '未分类' }} · {{ doc.chapter || '未分章' }} · {{ doc.chunkCount || 0 }} 块</span>
            </span>
          </button>
        </div>
      </div>

      <div class="param-grid">
        <label class="field compact"><span>Top-K</span><input v-model.number="form.topK" class="input" type="number" min="1" max="20" /></label>
        <label class="field compact"><span>RRF k</span><input v-model.number="form.rrfK" class="input" type="number" min="1" max="1000" /></label>
        <label class="field compact"><span>BM25 权重</span><input v-model.number="form.bm25Weight" class="input" type="number" min="0" max="10" step="0.1" /></label>
        <label class="field compact"><span>向量权重</span><input v-model.number="form.vectorWeight" class="input" type="number" min="0" max="10" step="0.1" /></label>
        <label class="field compact"><span>精确通道权重</span><input v-model.number="form.exactWeight" class="input" type="number" min="0" max="10" step="0.1" /></label>
      </div>

      <div class="control-row">
        <div class="toggle-row">
          <label class="switch-label"><input v-model="form.useRewrite" type="checkbox" /> 查询改写</label>
          <label class="switch-label"><input v-model="form.useRerank" type="checkbox" /> 本地重排</label>
        </div>
        <div class="preset-row">
          <span class="small muted">实验预设</span>
          <button class="mini-btn" @click="applyPreset('bm25')">仅 BM25</button>
          <button class="mini-btn" @click="applyPreset('vector')">仅向量</button>
          <button class="mini-btn" @click="applyPreset('hybrid')">混合</button>
          <button class="mini-btn primary" @click="applyPreset('full')">完整 RAG</button>
        </div>
      </div>

      <div class="chunk-param-row">
        <label class="field compact">
          <span>分块策略（本次调试临时重建，不改库）</span>
          <select v-model="form.chunkStrategy" class="select">
            <option value="stored">当前已入库分块</option>
            <option value="structure">结构感知（标题路径）</option>
            <option value="paragraph">段落聚合</option>
            <option value="fixed">固定窗口</option>
          </select>
        </label>
        <label class="field compact"><span>分块长度</span><input v-model.number="form.chunkSize" class="input" type="number" min="120" max="3000" step="50" /></label>
        <label class="field compact"><span>重叠长度</span><input v-model.number="form.chunkOverlap" class="input" type="number" min="0" max="900" step="20" /></label>
        <button class="btn btn-primary" :disabled="!canRun" @click="runDebug">
          <span v-if="running" class="spinner light"></span>
          <Icon v-else name="play" :size="14" />
          {{ running ? '检索中…' : '运行检索实验' }}
        </button>
      </div>
    </div>

    <div v-if="result" class="col" style="gap: 16px">
      <div class="card card-pad">
        <div class="row" style="justify-content: space-between; flex-wrap: wrap">
          <h3 style="font-size: 15px"><Icon name="sparkles" :size="16" /> 查询理解结果</h3>
          <span class="small muted">查询 {{ result.timingsMs?.queryMs ?? 0 }} ms · 检索 {{ result.timingsMs?.retrievalMs ?? 0 }} ms · 总耗时 {{ result.timingsMs?.totalMs ?? 0 }} ms</span>
        </div>
        <div class="analysis-grid">
          <div><span class="a-label">意图</span><span class="chip chip-purple">{{ intentText }}</span></div>
          <div><span class="a-label">课程 / 章节</span><span>{{ result.queryAnalysis?.course || '未设置' }} / {{ result.queryAnalysis?.chapter || '未设置' }}</span></div>
          <div><span class="a-label">是否调用改写模型</span><span>{{ result.queryAnalysis?.usedLlm ? '是' : '否（规则兜底）' }}</span></div>
          <div class="span-full"><span class="a-label">改写查询</span><span>{{ rewrittenText || '—' }}</span></div>
          <div v-if="result.queryAnalysis?.keywords?.length" class="span-full">
            <span class="a-label">关键词</span>
            <span v-for="k in result.queryAnalysis.keywords" :key="k" class="chip chip-primary" style="margin-right: 5px">{{ k }}</span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3><Icon name="chart" :size="16" /> 三路召回对照</h3><span class="small muted">每列展示该通道得分最高的候选</span></div>
        <div class="channel-grid">
          <div v-for="col in channelColumns" :key="col.label" class="channel-col">
            <div class="channel-title">{{ col.label }}</div>
            <div v-if="!col.items.length" class="small muted" style="padding: 8px 0">该通道无有效信号</div>
            <div v-for="row in col.items" :key="`${col.label}-${row.docId}-${row.chunkIndex}`" class="channel-hit">
              <div class="row" style="justify-content: space-between; gap: 6px">
                <span class="hit-doc">{{ row.docName }}<span v-if="row.page"> · p{{ row.page }}</span></span>
                <span class="hit-score">{{ fmt(row[col.label === 'BM25 稀疏' ? 'bm25' : col.label === '向量余弦' ? 'vector' : col.label === '知识点 / 标题' ? 'exact' : 'finalScore']) }}</span>
              </div>
              <div class="hit-snippet">{{ row.snippet }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3><Icon name="list" :size="16" /> 融合排序结果 <span class="chip chip-muted">{{ result.results.length }} 条</span></h3>
          <span class="small muted">排名、每路得分与命中来源均可解释</span>
        </div>
        <div v-if="!result.results.length" class="empty"><div class="empty-icon"><Icon name="inbox" :size="22" /></div><p>没有候选切片。可检查查询词或放宽权重配置。</p></div>
        <div v-else class="result-list">
          <div v-for="(row, index) in result.results" :key="`${row.docId}-${row.chunkIndex}`" class="result-row">
            <button type="button" class="result-main" @click="expanded = expanded === index ? -1 : index">
              <span class="rank-badge">#{{ index + 1 }}</span>
              <div class="grow" style="min-width: 0">
                <div class="result-title">
                  {{ row.docName }}
                  <span v-if="row.page" class="muted small">第 {{ row.page }} 页</span>
                  <span class="chip chip-muted">chunk {{ row.chunkIndex }}</span>
                  <span v-if="row.heading" class="heading-inline">{{ row.heading }}</span>
                </div>
                <div class="result-snippet">{{ row.snippet }}</div>
              </div>
              <span class="final-score">{{ fmt(row.finalScore) }}</span>
              <Icon :name="expanded === index ? 'close' : 'eye'" :size="14" />
            </button>
            <div v-if="expanded === index" class="result-detail">
              <div class="score-cards">
                <div class="score-card"><span>BM25 原始</span><b>{{ fmt(row.bm25, 2) }}</b><em>{{ row.rankBm25 ? `第 ${row.rankBm25} 名` : '未命中' }}</em></div>
                <div class="score-card"><span>向量余弦</span><b>{{ fmt(row.vector) }}</b><em>{{ row.rankVector ? `第 ${row.rankVector} 名` : '未命中' }}</em></div>
                <div class="score-card"><span>精确匹配</span><b>{{ fmt(row.exact) }}</b><em>{{ row.rankExact ? `第 ${row.rankExact} 名` : '未命中' }}</em></div>
                <div class="score-card"><span>RRF</span><b>{{ fmt(row.rrf, 5) }}</b><em>融合得分</em></div>
                <div class="score-card"><span>本地重排</span><b>{{ fmt(row.rerank) }}</b><em>词面覆盖近似</em></div>
                <div class="score-card highlight"><span>最终排序分</span><b>{{ fmt(row.finalScore) }}</b><em>第 {{ row.rankFinal }} 名</em></div>
              </div>
              <div class="content-box">
                <div class="content-label">切片原文（可用于核对命中是否合理）</div>
                <div class="content-text">{{ row.content }}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="grid grid-2" style="align-items: start">
      <div class="card">
        <div class="card-head">
          <h3><Icon name="lab" :size="16" /> 分块策略预览与对比</h3>
          <select v-model="chunkDocId" class="select" style="max-width: 240px" @change="showChunks = true">
            <option v-for="doc in readyDocs" :key="doc.docId" :value="doc.docId">{{ doc.fileName }}</option>
          </select>
        </div>
        <div v-if="!previewDoc" class="empty"><p>选择一篇可用于问答的资料后查看分块。</p></div>
        <div v-else style="padding: 0 16px 16px">
          <div class="row" style="gap: 8px; margin-bottom: 8px">
            <div class="small muted grow">对比当前入库分块与结构感知 / 段落聚合 / 固定窗口的块数、平均长度和标题覆盖率。</div>
            <button class="btn btn-sm btn-primary" @click="openChunks(previewDoc.docId)"><Icon name="eye" :size="14" /> 查看分块</button>
          </div>
          <div id="chunk-preview-anchor">
            <ChunkPreviewPanel v-if="showChunks && previewDoc" :doc-id="previewDoc.docId" />
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3><Icon name="save" :size="16" /> 调试样本查询</h3><span class="chip chip-muted">{{ samples.length }} 个</span></div>
        <div class="sample-form">
          <input v-model="sampleName" class="input" maxlength="80" placeholder="给样本起个名字（可选）" />
          <button class="btn btn-sm btn-primary" :disabled="!form.query.trim()" @click="saveSample"><Icon name="plus" :size="14" /> 保存当前查询</button>
        </div>
        <div v-if="!samples.length" class="empty" style="padding: 26px 12px"><p>还没有保存的样本。填写一个查询后点击“保存当前查询”，下次可一键载入复现实验。</p></div>
        <div v-else class="sample-list">
          <div v-for="sample in samples" :key="sample.id" class="sample-row">
            <div class="grow" style="min-width: 0">
              <div class="sample-name">{{ sample.name }}</div>
              <div class="sample-query">{{ sample.query }}</div>
              <div class="sample-meta">{{ (sample.docIds || []).length }} 篇资料 · {{ sample.config?.chunkStrategy || 'stored' }} · Top-{{ sample.config?.topK || 6 }}</div>
            </div>
            <button class="btn btn-sm" @click="applySample(sample)">载入</button>
            <button class="icon-btn" title="删除样本" @click="removeSample(sample)"><Icon name="trash" :size="13" /></button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.debug-hero { background: linear-gradient(135deg, #ffffff 0%, #f6f7ff 60%, #f2f4ff 100%); }
.hero-head { display: flex; align-items: center; justify-content: flex-end; gap: 14px; }
.eyebrow { display: inline-flex; align-items: center; gap: 6px; color: var(--primary-600); font-size: 11.5px; font-weight: 750; letter-spacing: .06em; }
.doc-pick-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 8px; }
.doc-pick { display: flex; align-items: center; gap: 9px; padding: 9px 11px; border: 1px solid var(--line); border-radius: 10px; background: #fff; text-align: left; cursor: pointer; }
.doc-pick:hover { border-color: #b7bdf5; background: #fafaff; }
.doc-pick.on { border-color: #8b96f3; background: #eef2ff; box-shadow: 0 0 0 2px rgba(99, 102, 241, .09); }
.doc-check { width: 16px; height: 16px; border: 1.5px solid #ccd1e7; border-radius: 4px; display: flex; align-items: center; justify-content: center; color: #fff; flex: none; }
.doc-pick.on .doc-check { background: var(--primary); border-color: var(--primary); }
.doc-pick-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.doc-pick-name { font-size: 12.5px; font-weight: 650; color: var(--text-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.doc-pick-meta { font-size: 10.8px; color: var(--text-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.param-grid { display: grid; grid-template-columns: repeat(5, minmax(100px, 1fr)); gap: 9px; margin-top: 13px; }
.field.compact { display: flex; flex-direction: column; gap: 4px; font-size: 11.5px; color: var(--text-3); }
.field.compact .input, .field.compact .select { padding: 7px 9px; font-size: 12.5px; }
.control-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
.toggle-row, .preset-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.switch-label { display: inline-flex; align-items: center; gap: 5px; padding: 5px 10px; border: 1px solid var(--line); border-radius: 999px; font-size: 12px; color: var(--text-2); cursor: pointer; background: #fff; }
.switch-label input { accent-color: var(--primary); }
.mini-btn { border: 1px solid var(--line); border-radius: 7px; background: #fff; color: var(--text-2); font-size: 11.5px; padding: 4px 8px; cursor: pointer; }
.mini-btn:hover { border-color: #b7bdf5; color: var(--primary-600); }
.mini-btn.primary { background: #eef2ff; color: var(--primary-600); border-color: #c7d2fe; }
.chunk-param-row { display: flex; align-items: flex-end; gap: 10px; flex-wrap: wrap; margin-top: 13px; padding-top: 13px; border-top: 1px dashed #e2e3f4; }
.chunk-param-row .field:first-child { flex: 1; min-width: 220px; }
.chunk-param-row .field.compact:not(:first-child) { width: 110px; }
.analysis-grid { display: grid; grid-template-columns: 1fr 1.4fr 1fr; gap: 10px 16px; margin-top: 12px; font-size: 12.5px; color: var(--text-2); align-items: start; }
.a-label { display: block; color: var(--text-3); font-size: 11px; margin-bottom: 3px; }
.span-full { grid-column: 1 / -1; }
.channel-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; padding: 0 16px 16px; }
.channel-col { min-width: 0; border: 1px solid var(--line); border-radius: 11px; padding: 10px; background: #fbfbfe; }
.channel-title { font-size: 12px; font-weight: 750; color: var(--primary-600); margin-bottom: 7px; }
.channel-hit { padding: 6px 0; border-top: 1px dashed #e4e5f3; }
.channel-hit:first-of-type { border-top: none; padding-top: 0; }
.hit-doc { font-size: 11.5px; font-weight: 650; color: var(--text-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hit-score { font-family: Consolas, monospace; color: var(--primary-600); font-size: 11.5px; flex: none; }
.hit-snippet { margin-top: 3px; font-size: 11px; color: var(--text-3); line-height: 1.55; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.result-list { display: flex; flex-direction: column; }
.result-row { border-bottom: 1px solid var(--line); }
.result-row:last-child { border-bottom: none; }
.result-main { width: 100%; display: flex; align-items: flex-start; gap: 10px; padding: 12px 16px; border: 0; background: transparent; text-align: left; cursor: pointer; color: var(--text-2); }
.result-main:hover { background: #fafaff; }
.rank-badge { width: 32px; height: 32px; border-radius: 9px; display: flex; align-items: center; justify-content: center; background: #eef2ff; color: var(--primary-600); font-weight: 750; font-size: 12px; flex: none; }
.result-title { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 12.8px; font-weight: 650; }
.heading-inline { color: var(--text-3); font-weight: 400; font-size: 11.3px; }
.result-snippet { margin-top: 4px; font-size: 12px; line-height: 1.6; color: var(--text-3); }
.final-score { font-family: Consolas, monospace; font-weight: 700; color: var(--primary-600); font-size: 13px; flex: none; padding-top: 5px; }
.result-detail { padding: 0 16px 14px 58px; }
.score-cards { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 7px; }
.score-card { border: 1px solid var(--line); border-radius: 9px; padding: 7px 8px; background: #fbfbfe; display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.score-card span { font-size: 10.5px; color: var(--text-3); }
.score-card b { font-family: Consolas, monospace; font-size: 15px; color: var(--text-1); }
.score-card em { font-style: normal; font-size: 10.5px; color: var(--text-3); }
.score-card.highlight { background: #eef2ff; border-color: #c7d2fe; }
.content-box { margin-top: 9px; border: 1px dashed #d8dcf2; border-radius: 10px; padding: 10px 12px; background: #fcfcff; }
.content-label { font-size: 10.8px; color: var(--text-3); margin-bottom: 5px; font-weight: 650; }
.content-text { font-size: 12.3px; line-height: 1.75; color: var(--text-2); white-space: pre-wrap; word-break: break-word; max-height: 250px; overflow: auto; }
.sample-form { display: flex; gap: 8px; padding: 0 16px 11px; }
.sample-form .input { flex: 1; padding: 7px 9px; font-size: 12.5px; }
.sample-list { max-height: 360px; overflow: auto; padding: 0 16px 12px; display: flex; flex-direction: column; gap: 7px; }
.sample-row { flex: 0 0 auto; display: flex; align-items: center; gap: 6px; padding: 8px 9px; border: 1px solid var(--line); border-radius: 9px; background: #fbfbfe; }
.sample-name { font-size: 12.3px; font-weight: 650; color: var(--text-2); }
.sample-query { font-size: 11.5px; color: var(--text-3); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sample-meta { font-size: 10.5px; color: #a3a7bc; margin-top: 2px; }
@media (max-width: 1100px) { .channel-grid { grid-template-columns: repeat(2, 1fr); } .score-cards { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 820px) { .param-grid { grid-template-columns: repeat(2, 1fr); } .analysis-grid { grid-template-columns: 1fr; } .channel-grid { grid-template-columns: 1fr; } .result-detail { padding-left: 16px; } .score-cards { grid-template-columns: repeat(2, 1fr); } }
</style>
