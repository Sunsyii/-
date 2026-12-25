import { reactive } from 'vue'

const STORAGE_KEY = 'studymate.auth'

function readSaved() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

const saved = readSaved() || {}

// 极简登录态（不引额外状态库）：token + 当前用户基础信息
export const auth = reactive({
  token: saved.token || '',
  user: saved.user || null
})

function persist() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ token: auth.token, user: auth.user }))
}

export function saveAuth({ token, user }) {
  if (token) auth.token = token
  if (user) auth.user = { ...(auth.user || {}), ...user }
  persist()
}

export function updateUser(patch) {
  auth.user = { ...(auth.user || {}), ...patch }
  persist()
}

export function clearAuth() {
  auth.token = ''
  auth.user = null
  localStorage.removeItem(STORAGE_KEY)
}
