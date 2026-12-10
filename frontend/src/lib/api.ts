// One place for every call to the backend: base URL, token, and error handling.

const BASE = (import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')
const TOKEN_KEY = 'blog_agent_token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** Called when the token is missing or expired, so the app can go back to login. */
let onUnauthorized: () => void = () => {}
export function setUnauthorizedHandler(handler: () => void) {
  onUnauthorized = handler
}

/** FastAPI errors come as {"detail": "text"} or {"detail": [{msg: ...}]}. */
function errorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown })?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d) => d?.msg ?? String(d)).join('; ')
  return `Request failed (${status})`
}

export async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  const token = tokenStore.get()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  // a JSON body gets a JSON content type; FormData sets its own
  if (typeof init.body === 'string') headers.set('Content-Type', 'application/json')

  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, { ...init, headers })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. It may be waking up; try again in a minute.')
  }

  if (response.status === 401 && token) {
    tokenStore.clear()
    onUnauthorized()
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(response.status, errorMessage(body, response.status))
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export const json = (data: unknown) => JSON.stringify(data)

// ---------- auth ----------

export async function login(email: string, password: string): Promise<void> {
  // OAuth2 password form: the email goes in "username"
  const form = new URLSearchParams({ username: email, password })
  const data = await request<{ access_token: string }>('/auth/login', {
    method: 'POST',
    body: form,
  })
  tokenStore.set(data.access_token)
}

export type Me = { id: string; email: string }
export const getMe = () => request<Me>('/auth/me')

// ---------- runs ----------

export type RunStatus = 'running' | 'waiting_for_approval' | 'completed' | 'failed' | 'aborted'

export type RunSummary = {
  run_id: string
  topic: string
  status: RunStatus
  created_at: string
}

export const listRuns = () => request<RunSummary[]>('/runs?limit=50')