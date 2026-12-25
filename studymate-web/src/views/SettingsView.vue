<script setup>
import { computed, onMounted, ref } from 'vue'
import Icon from '../components/Icon.vue'
import ModalDialog from '../components/ModalDialog.vue'
import { chatApi, settingsApi } from '../api'
import { toast } from '../utils/toast'

const loading = ref(true)
const saving = ref(false)
const testing = ref(false)
const resetOpen = ref(false)
const resetting = ref(false)

const config = ref({
  model: '',
  baseUrl: '',
  apiKeySet: false,
  apiKeyMasked: '',
  source: 'default',
  defaultModel: ''
})
const suggestions = ref([])
const form = ref({ model: '', baseUrl: '', apiKey: '' })
const testResult = ref(null)

const usingCustom = computed(() => config.value.source === 'user')
const effectiveModel = computed(() => config.value.model || config.value.defaultModel || '系统默认')
const keyMask = computed(() => config.value.apiKeyMasked || '')

// 允许的模型名字符（与后端一致）：字母数字开头，可含 . _ : - / @ + 与空格
const MODEL_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:\-/@+ ]{0,63}$/
const BASE_URL_PATTERN = /^https?:\/\/\S+$/i

/** 用户可能粘的是展示名（DeepSeek V4 Pro），能对上建议清单就换成 id */
function resolveModel(value) {
  const text = String(value || '').trim()
  if (!text) return ''
  const lower = text.toLowerCase()
  const hit =
    suggestions.value.find((item) => String(item.id).toLowerCase() === lower) ||
    suggestions.value.find((item) => String(item.label || '').toLowerCase() === lower)
  return hit ? hit.id : text
}

function validateForm() {
  const model = resolveModel(form.value.model)
  const baseUrl = form.value.baseUrl.trim()
  const apiKey = form.value.apiKey.trim()

  if (model.includes(' ')) {
    return `「${model}」不是模型 id（模型名里不能有空格），请从下面的可用模型里选一个`
  }
  if (model && !MODEL_PATTERN.test(model)) {
    return '模型名只能包含字母、数字和 . _ : - / @ +，最长 64 个字符'
  }
  if (baseUrl && !BASE_URL_PATTERN.test(baseUrl)) {
    return 'API 地址需以 http:// 或 https:// 开头'
  }
  if (baseUrl.length > 255) {
    return 'API 地址不能超过 255 个字符'
  }
  if (apiKey.length > 512) {
    return 'API Key 不能超过 512 个字符'
  }
  return ''
}

function applyConfig(data) {
  config.value = { ...config.value, ...(data || {}) }
  form.value.model = config.value.model || ''
  form.value.baseUrl = config.value.baseUrl || ''
  form.value.apiKey = ''
}

async function load() {
  loading.value = true
  try {
    // 两个请求互不阻塞：模型清单拿不到（AI 服务未启动）时也能正常看配置
    const [cfg, models] = await Promise.allSettled([settingsApi.get(), chatApi.models()])
    if (cfg.status === 'fulfilled') applyConfig(cfg.value)
    if (models.status === 'fulfilled') suggestions.value = models.value?.models || []
  } finally {
    loading.value = false
  }
}

function currentForm() {
  return {
    model: resolveModel(form.value.model),
    baseUrl: form.value.baseUrl.trim(),
    apiKey: form.value.apiKey.trim()
  }
}

async function save() {
  if (!form.value.model.trim() && !form.value.baseUrl.trim() && !form.value.apiKey.trim()) {
    toast.error('请至少填写模型名、API 地址或 API Key')
    return
  }
  const problem = validateForm()
  if (problem) {
    toast.error(problem)
    return
  }
  form.value.model = resolveModel(form.value.model)
  saving.value = true
  try {
    applyConfig(await settingsApi.save(currentForm()))
    toast.success('模型设置已保存')
  } catch {
    /* 统一提示 */
  } finally {
    saving.value = false
  }
}

async function test() {
  const problem = validateForm()
  if (problem) {
    toast.error(problem)
    return
  }
  form.value.model = resolveModel(form.value.model)
  testing.value = true
  testResult.value = null
  try {
    const data = await settingsApi.test(currentForm())
    testResult.value = data
    toast.success(`连接成功：${data?.model || ''}`)
  } catch {
    /* 失败原因由后端统一提示 */
  } finally {
    testing.value = false
  }
}

async function confirmReset() {
  resetting.value = true
  try {
    applyConfig(await settingsApi.reset())
    testResult.value = null
    resetOpen.value = false
    toast.success('已恢复系统默认模型')
  } catch {
    /* 统一提示 */
  } finally {
    resetting.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page-narrow" style="display: flex; flex-direction: column; gap: 16px">
    <div v-if="loading" class="card card-body loading-block"><span class="spinner"></span> 读取配置中…</div>

    <template v-else>
      <!-- 当前生效 -->
      <section class="card">
        <div class="card-head">
          <h3><Icon name="settings" :size="16" /> 当前生效的模型</h3>
          <span class="chip" :class="usingCustom ? 'chip-primary' : 'chip-muted'">
            <Icon :name="usingCustom ? 'key' : 'book'" :size="12" />
            {{ usingCustom ? '我的配置' : '系统默认' }}
          </span>
        </div>
        <div class="card-body" style="display: flex; flex-direction: column; gap: 12px">
          <div class="kv">
            <span class="k">模型</span>
            <span class="v">{{ effectiveModel }}</span>
          </div>
          <div class="kv">
            <span class="k">API 地址</span>
            <span class="v">{{ config.baseUrl || '系统默认（服务端 .env 配置）' }}</span>
          </div>
          <div class="kv">
            <span class="k">API Key</span>
            <span class="v">
              <template v-if="config.apiKeySet">
                已保存 <code class="mono">{{ keyMask }}</code>
              </template>
              <template v-else>未单独配置（使用服务端密钥）</template>
            </span>
          </div>
          <p class="small muted" style="line-height: 1.7; margin: 0">
            这套配置只影响<strong>你自己</strong>的智能问答（含选中资料后的增强回答）和学习工具调用；保存后立即生效，无需重启服务。
          </p>
        </div>
      </section>

      <!-- 表单 -->
      <section class="card">
        <div class="card-head">
          <h3><Icon name="key" :size="16" /> 使用我自己的模型服务</h3>
          <span class="small muted">OpenAI 兼容接口</span>
        </div>
        <div class="card-body" style="display: flex; flex-direction: column; gap: 16px">
          <div class="field">
            <label>模型名</label>
            <input
              v-model="form.model"
              class="input"
              list="settings-models"
              maxlength="64"
              spellcheck="false"
              placeholder="例如 deepseek-flash"
            />
            <datalist id="settings-models">
              <option v-for="item in suggestions" :key="item.id" :value="item.id">{{ item.label }}</option>
            </datalist>
            <div v-if="suggestions.length" class="row" style="gap: 6px; flex-wrap: wrap; margin-top: 2px">
              <span class="small muted">可用模型：</span>
              <button
                v-for="item in suggestions"
                :key="item.id"
                type="button"
                class="chip chip-muted model-chip"
                :class="{ on: form.model === item.id }"
                :title="item.label"
                @click="form.model = item.id"
              >
                {{ item.id }}
              </button>
            </div>
            <span class="small muted">点上面的模型直接填入；留空则用系统默认模型（{{ config.defaultModel || '—' }}）。</span>
          </div>

          <div class="field">
            <label>API 地址（Base URL）</label>
            <input
              v-model="form.baseUrl"
              class="input"
              maxlength="255"
              spellcheck="false"
              placeholder="https://api.deepseek.com"
            />
            <span class="small muted">
              填到「/v1」之前或之后通常都行：DeepSeek 填 <code class="mono">https://api.deepseek.com</code>，
              其他兼容服务常见形式是 <code class="mono">https://your-host/v1</code>。
            </span>
          </div>

          <div class="field">
            <label>API Key</label>
            <input
              v-model="form.apiKey"
              class="input"
              type="password"
              maxlength="512"
              autocomplete="new-password"
              :placeholder="config.apiKeySet ? `已保存（${keyMask}），留空不修改` : '粘贴你的 API Key'"
            />
            <span class="small muted">
              密钥用 AES-GCM 加密后保存在服务端，接口只回显后四位，浏览器不会拿到明文。
            </span>
          </div>

          <div v-if="testResult" class="test-ok">
            <Icon name="check" :size="15" />
            <div>
              <div style="font-weight: 600">连接成功</div>
              <div class="small muted">
                模型 <code class="mono">{{ testResult.model }}</code> · 地址
                <code class="mono">{{ testResult.baseUrl }}</code>
                <template v-if="testResult.reply"> · 回复「{{ testResult.reply }}」</template>
              </div>
            </div>
          </div>

          <div class="row" style="gap: 10px; flex-wrap: wrap">
            <button class="btn btn-primary" :disabled="saving" @click="save">
              <span v-if="saving" class="spinner light"></span>
              <Icon v-else name="check" :size="15" />
              {{ saving ? '保存中…' : '保存' }}
            </button>
            <button class="btn" :disabled="testing" @click="test">
              <span v-if="testing" class="spinner"></span>
              <Icon v-else name="refresh" :size="15" />
              {{ testing ? '测试中…' : '测试连接' }}
            </button>
            <button class="btn btn-ghost" :disabled="!usingCustom" @click="resetOpen = true">
              <Icon name="trash" :size="14" /> 恢复默认
            </button>
          </div>
        </div>
      </section>

      <p class="small muted" style="line-height: 1.8; margin: 0 4px">
        提示：如果测试连接提示「模型不可用，当前仅支持 …」，说明该地址下没有你填的模型；请按提示改成可用的模型名。
        如果提示「连接失败，请检查 API 地址与密钥」，多半是地址少/多了路径或 Key 不对。
      </p>
    </template>

    <ModalDialog v-model:open="resetOpen" title="恢复系统默认" width="420px">
      <p style="line-height: 1.8">
        将删除你保存的<strong>模型名、API 地址与密钥</strong>，之后的提问改用系统默认配置。确定继续吗？
      </p>
      <template #footer>
        <button class="btn" @click="resetOpen = false">取消</button>
        <button class="btn btn-danger" :disabled="resetting" @click="confirmReset">
          {{ resetting ? '处理中…' : '确认恢复' }}
        </button>
      </template>
    </ModalDialog>
  </div>
</template>

<style scoped>
.kv {
  display: flex;
  gap: 12px;
  align-items: baseline;
  font-size: 13px;
}
.kv .k {
  width: 76px;
  flex: none;
  color: var(--text-3);
}
.kv .v {
  color: var(--text);
  word-break: break-all;
}
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  background: #f1f2f9;
  padding: 1px 6px;
  border-radius: 6px;
}
.model-chip {
  border: 1px solid transparent;
  cursor: pointer;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11.5px;
  padding: 2px 9px;
  transition: all 0.15s ease;
}
.model-chip:hover {
  border-color: #c7ccf7;
  background: #eef2ff;
  color: var(--primary-600);
}
.model-chip.on {
  background: var(--primary-soft);
  border-color: #c7ccf7;
  color: var(--primary-600);
}
.test-ok {
  display: flex;
  gap: 10px;
  align-items: flex-start;
  padding: 12px 14px;
  border-radius: 12px;
  background: #e8f9f1;
  color: #0c8c63;
}
</style>
