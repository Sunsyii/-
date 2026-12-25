export function formatFileSize(bytes) {
  const size = Number(bytes) || 0
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1024 / 1024).toFixed(2)} MB`
}

// 后端统一返回 "yyyy-MM-dd HH:mm:ss" / "yyyy-MM-dd"
export function formatDateTime(value) {
  return value ? String(value) : '—'
}

export function shortDateTime(value) {
  if (!value) return '—'
  const text = String(value)
  return text.length >= 16 ? text.slice(5, 16) : text
}

export function relativeTime(value) {
  if (!value) return ''
  const time = new Date(String(value).replace(/-/g, '/')).getTime()
  if (Number.isNaN(time)) return String(value)
  const diff = Date.now() - time
  if (diff < 60 * 1000) return '刚刚'
  if (diff < 60 * 60 * 1000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 24 * 60 * 60 * 1000) return `${Math.floor(diff / 3600000)} 小时前`
  if (diff < 48 * 60 * 60 * 1000) return '昨天'
  return shortDateTime(value)
}

export function percentText(value) {
  const num = Number(value)
  return `${(Number.isFinite(num) ? num : 0).toFixed(1)}%`
}

export function truncate(text, max = 40) {
  const str = String(text ?? '')
  return str.length > max ? `${str.slice(0, max)}…` : str
}

export const DOC_STATUS = {
  PARSING: { text: '解析中', tone: 'warning' },
  READY: { text: '可用于问答', tone: 'success' },
  FAILED: { text: '解析失败', tone: 'danger' }
}

export const RECORD_TYPE = {
  question: { text: '智能问答', tone: 'primary' },
  doc_qa: { text: '资料增强问答', tone: 'info' },
  exercise: { text: '练习题', tone: 'success' },
  summary: { text: '知识点总结', tone: 'warning' },
  advice: { text: '学习建议', tone: 'purple' }
}

export const DIFFICULTY_LABEL = {
  easy: '简单',
  medium: '中等',
  hard: '困难'
}

export const QUESTION_TYPE_LABEL = {
  choice: '选择题',
  short_answer: '简答题',
  mixed: '混合题型'
}

export function docStatus(status) {
  return DOC_STATUS[status] || { text: status || '未知', tone: 'muted' }
}

export function recordType(type) {
  return RECORD_TYPE[type] || { text: type || '记录', tone: 'muted' }
}
