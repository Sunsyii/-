import axios from 'axios'
import { auth, clearAuth } from '../store/auth'
import { toast } from '../utils/toast'

/**
 * 统一请求封装
 * - 契约：所有接口 HTTP 200 + { code: 1 成功 / 0 失败, msg, data }，仅登录态失效返回 HTTP 401
 * - 前端只和 Java(:8080) 通信，开发期通过 Vite 代理 /api
 */
export class ApiError extends Error {
  constructor(message, body) {
    super(message)
    this.name = 'ApiError'
    this.body = body
  }
}

const http = axios.create({
  baseURL: '/api',
  timeout: 150000 // 模型生成类接口（问答/出题/总结/建议）可能较慢，Java 侧读超时 120s
})

http.interceptors.request.use((config) => {
  if (auth.token) config.headers.token = auth.token
  return config
})

let redirecting = false

http.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 1) return body.data ?? null
      const error = new ApiError(body.msg || '未知错误', body)
      toast.error(error.message) // 失败文案统一用后端 msg，不在前端硬编码
      return Promise.reject(error)
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    const body = error.response?.data
    if (status === 401) {
      clearAuth()
      if (!redirecting) {
        redirecting = true
        toast.error(body?.msg || '登录已过期，请重新登录')
        const redirect = encodeURIComponent(window.location.pathname + window.location.search)
        window.setTimeout(() => {
          window.location.href = `/login?redirect=${redirect}`
        }, 500)
      }
      return Promise.reject(new ApiError('用户未登录', body))
    }
    const message =
      body?.msg ||
      (error.code === 'ECONNABORTED' ? '请求超时，请稍后重试' : '网络异常，请确认 Java 后端(:8080) 已启动')
    toast.error(message)
    return Promise.reject(new ApiError(message, body))
  }
)

/* ---------------- 模块 A：用户管理 ---------------- */
export const userApi = {
  register: (data) => http.post('/user/register', data),
  login: (data) => http.post('/user/login', data),
  profile: () => http.get('/user/profile'),
  updateProfile: (data) => http.put('/user/profile', data),
  /** 上传头像（multipart，字段名 file），返回更新后的个人信息 */
  uploadAvatar: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return http.post('/user/avatar', formData, { timeout: 60000 })
  },
  changePassword: (data) => http.put('/user/password', data)
}

/* ---------------- 模块 B：智能问答 ---------------- */
export const chatApi = {
  send: (data) => http.post('/chat/send', data),
  /** 提问界面可切换的模型清单：{ defaultModel, models: [{ id, label }] } */
  models: () => http.get('/chat/models'),
  sessions: ({ page = 1, pageSize = 10 } = {}) => http.get('/chat/sessions', { params: { page, pageSize } }),
  messages: async (sessionId) => {
    const data = await http.get(`/chat/sessions/${sessionId}/messages`)
    return Array.isArray(data) ? data : data?.messages || []
  },
  removeSession: (sessionId) => http.delete(`/chat/sessions/${sessionId}`),
  renameSession: (sessionId, title) => http.put(`/chat/sessions/${sessionId}`, { title })
}

/* ---------------- 模块 C：课程资料 ---------------- */
export const docApi = {
  upload: (file, meta = {}, onProgress, scope = 'personal') => {
    const formData = new FormData()
    formData.append('file', file)
    if (meta.course) formData.append('course', meta.course)
    if (meta.chapter) formData.append('chapter', meta.chapter)
    if (meta.version) formData.append('version', meta.version)
    formData.append('scope', scope)
    // 不要手动设置 Content-Type，浏览器会自动带 boundary
    return http.post('/docs/upload', formData, {
      timeout: 120000,
      onUploadProgress: (event) => {
        if (onProgress && event.total) onProgress(Math.round((event.loaded * 100) / event.total))
      }
    })
  },
  list: ({ page = 1, pageSize = 10, scope = 'personal' } = {}) => http.get('/docs', { params: { page, pageSize, scope } }),
  detail: (docId) => http.get(`/docs/${docId}`),
  remove: (docId) => http.delete(`/docs/${docId}`),
  qa: (data) => http.post('/docs/qa', data),
  updateMetadata: (docId, data) => http.put(`/docs/${docId}/metadata`, data),
  retry: (docId) => http.post(`/docs/${docId}/retry`),
  reindex: (docId) => http.post(`/docs/${docId}/reindex`),
  previewChunks: (docId, data) => http.post(`/docs/${docId}/chunks/preview`, data)
}

/* ---------------- 模块 D：学习内容生成 ---------------- */
export const generateApi = {
  exercise: (data) => http.post('/generate/exercise', data),
  summary: (data) => http.post('/generate/summary', data),
  advice: (data) => http.post('/generate/advice', data),
  records: ({ type, page = 1, pageSize = 10 } = {}) =>
    http.get('/generate/records', { params: { type: type || undefined, page, pageSize } }),
  recordDetail: (recordId) => http.get(`/generate/records/${recordId}`),
  feedback: (data) => http.post('/generate/exercise/feedback', data)
}

/* ---------------- 模块 E：学习记录分析 ---------------- */
export const analyticsApi = {
  overview: () => http.get('/analytics/overview'),
  trend: (days) => http.get('/analytics/trend', { params: { days } }),
  knowledgePoints: async (top = 10) => {
    const data = await http.get('/analytics/knowledge-points', { params: { top } })
    return Array.isArray(data) ? data : data?.items || []
  },
  weakPoints: async () => {
    const data = await http.get('/analytics/weak-points')
    return Array.isArray(data) ? data : data?.items || []
  },
  records: ({ type, page = 1, pageSize = 10 } = {}) =>
    http.get('/records', { params: { recordType: type || undefined, page, pageSize } })
}

/* ---------------- 模块 F：模型设置（自己的模型 / API 地址 / 密钥） ---------------- */
export const settingsApi = {
  /** 当前配置：{ model, baseUrl, apiKeySet, apiKeyMasked, source, defaultModel } */
  get: () => http.get('/settings/model'),
  /** 保存；apiKey 留空表示不修改已保存的密钥 */
  save: (data) => http.put('/settings/model', data),
  /** 恢复系统默认 */
  reset: () => http.delete('/settings/model'),
  /** 用当前/刚填的配置发一次真实请求验证连通性 */
  test: (data) => http.post('/settings/model/test', data)
}

/* ---------------- 模块 G：回答反馈 ---------------- */
export const feedbackApi = {
  submit: (data) => http.post('/feedback', data)
}

/* ---------------- 模块 H：资料收藏 ---------------- */
export const favoriteApi = {
  list: () => http.get('/favorites'),
  add: (docId) => http.post(`/favorites/${docId}`),
  remove: (docId) => http.delete(`/favorites/${docId}`)
}

/* ---------------- 资料纠错（默认共享资料库） ---------------- */
export const docFeedbackApi = {
  submit: (data) => http.post('/doc-feedback', data)
}

/* ---------------- 学习社区 ---------------- */
export const communityApi = {
  posts: ({ type, page = 1, pageSize = 10 } = {}) =>
    http.get('/community/posts', { params: { type: type && type !== 'all' ? type : undefined, page, pageSize } }),
  create: (data) => http.post('/community/posts', data),
  detail: (postId) => http.get(`/community/posts/${postId}`),
  remove: (postId) => http.delete(`/community/posts/${postId}`),
  togglePostLike: (postId) => http.post(`/community/posts/${postId}/like`),
  addComment: (postId, data) => http.post(`/community/posts/${postId}/comments`, data),
  deleteComment: (commentId) => http.delete(`/community/comments/${commentId}`),
  toggleCommentLike: (commentId) => http.post(`/community/comments/${commentId}/like`),
  aiAnswer: (postId) => http.post(`/community/posts/${postId}/ai-answer`, {}, { timeout: 180000 }),
  share: (postId) => http.post(`/community/posts/${postId}/share`),
  setVisibility: (postId, visibility) => http.put(`/community/posts/${postId}/visibility`, { visibility }),
  download: (postId) => http.get(`/community/posts/${postId}/download`, { responseType: 'blob', timeout: 120000 }),
  report: (data) => http.post('/community/reports', data)
}

/* ---------------- 模块 I：RAG 检索调试台 ---------------- */
export const ragApi = {
  debug: (data) => http.post('/rag/debug', data),
  samples: () => http.get('/rag/samples'),
  addSample: (data) => http.post('/rag/samples', data),
  removeSample: (id) => http.delete(`/rag/samples/${id}`)
}

/* ---------------- 模块 J：评测与实验 ---------------- */
export const evalApi = {
  samples: () => http.get('/eval/samples'),
  addSample: (data) => http.post('/eval/samples', data),
  removeSample: (id) => http.delete(`/eval/samples/${id}`),
  run: (data) => http.post('/eval/run', data, { timeout: 360000 }),
  tools: (data) => http.post('/eval/tools/evaluate', data, { timeout: 180000 })
}

/* ---------------- 模块 K：反馈运营与系统管理（管理员） ---------------- */
export const adminApi = {
  users: () => http.get('/admin/users'),
  updateRole: (userId, role) => http.put(`/admin/users/${userId}/role`, { role }),
  updateUser: (userId, data) => http.put(`/admin/users/${userId}`, data),
  reports: (status) => http.get('/admin/reports', { params: { status: status || undefined } }),
  handleReport: (id, data) => http.put(`/admin/reports/${id}`, data),
  badcases: () => http.get('/admin/feedback/badcases'),
  stats: () => http.get('/admin/feedback/stats'),
  updateFeedback: (id, data) => http.put(`/admin/feedback/${id}`, data),
  docFeedback: () => http.get('/admin/doc-feedback'),
  updateDocFeedback: (id, data) => http.put(`/admin/doc-feedback/${id}`, data),
  system: () => http.get('/admin/system')
}

export default http
