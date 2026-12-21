import axios, { AxiosError } from 'axios'

const TOKEN_KEY = 'taskrota.token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? '/api',
  timeout: 20000,
})

api.interceptors.request.use((config) => {
  const t = tokenStore.get()
  if (t) config.headers.Authorization = `Bearer ${t}`
  return config
})

// A missing, expired or forged token ends the session (FR-03).
let onUnauthorized: () => void = () => {}
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn
}

api.interceptors.response.use(
  (r) => r,
  (error: AxiosError) => {
    const url = error.config?.url ?? ''
    if (error.response?.status === 401 && !url.startsWith('/auth/')) {
      tokenStore.clear()
      onUnauthorized()
    }
    return Promise.reject(error)
  },
)

/** The backend's message for an error, or a general one. */
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = (error.response?.data as { detail?: unknown } | undefined)?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string; loc?: unknown[] }
      const field = first.loc?.[first.loc.length - 1]
      const msg = (first.msg ?? 'Invalid value').replace(/^Value error, /, '')
      return field && field !== 'body' ? `${String(field).replace('_', ' ')}: ${msg}` : msg
    }
    if (!error.response) return 'Cannot reach the server. Check your connection.'
  }
  return 'Something went wrong. Please try again.'
}
