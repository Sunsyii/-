import { reactive } from 'vue'

let seq = 0

export const toasts = reactive([])

export function dismissToast(id) {
  const index = toasts.findIndex((t) => t.id === id)
  if (index > -1) toasts.splice(index, 1)
}

export function pushToast(message, type = 'info', duration = 3200) {
  if (!message) return
  const id = ++seq
  toasts.push({ id, message: String(message), type })
  window.setTimeout(() => dismissToast(id), duration)
}

export const toast = {
  success: (msg) => pushToast(msg, 'success'),
  error: (msg) => pushToast(msg, 'error', 4500),
  info: (msg) => pushToast(msg, 'info')
}
