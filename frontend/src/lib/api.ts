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

export type Me = { id: string; email: string; seen_samples: boolean }
export const getMe = () => request<Me>('/auth/me')

/** Which sign-in options the server offers (the Google client ID, if set up). */
export const getAuthConfig = () => request<{ google_client_id: string | null }>('/auth/config')

/** Exchange the ID token from Google's button for our own login token. */
export async function loginWithGoogle(credential: string): Promise<void> {
  const data = await request<{ access_token: string }>('/auth/google', {
    method: 'POST',
    body: json({ credential }),
  })
  tokenStore.set(data.access_token)
}

export const markSamplesSeen = () => request<void>('/auth/me/seen-samples', { method: 'POST' })

// ---------- runs ----------

export type RunStatus = 'running' | 'waiting_for_approval' | 'completed' | 'failed' | 'aborted'

export type RunSummary = {
  run_id: string
  topic: string
  status: RunStatus
  created_at: string
  /** null for blogs made before usage was recorded */
  usage?: { total_tokens: number; cost_usd: number | null; cost_partial: boolean; images: number } | null
}

export type StageUsage = { stage: string; input_tokens: number; output_tokens: number }

export type RunUsage = {
  provider: AiProvider
  model: string
  input_tokens: number
  output_tokens: number
  total_tokens: number
  calls: number
   cost_usd: number | null
  /** some pictures have no known price, so the cost leaves them out */
  cost_partial: boolean
  stages: StageUsage[]
  images: { count: number; provider: string; model: string; cost_usd: number | null } | null
}

export const listRuns = () => request<RunSummary[]>('/runs?limit=50')

// ---------- one run ----------

export type SubTopic = { id?: string; title: string; description: string; keywords: string[] }

export type Pause =
  | { type: 'approve_sub_topics'; sub_topics: SubTopic[] }
  | {
      type: 'review_blog'
      markdown: string
      html: string
      evaluator_score: number
      evaluator_issues: string[]
      below_quality_bar: boolean
      notice: string
    }
  | {
      type: 'choose_output'
      title: string
      description: string
      available_platforms: string[]
      download_formats: string[]
    }

export type Publication = { platform: string; url: string | null; draft: boolean }

export type SectionProgress = {
  id: string
  title: string
  status: 'waiting' | 'searching' | 'reading' | 'checking' | 'done' | 'failed'
  query: string | null
  sources: number | null
  score: number | null
  attempt: number
}

export type RunDetail = RunSummary & {
  error: string | null
  pause: Pause | null
  warnings: string[]
  downloads: string[]
  publications: Publication[]
  progress?: { sections: SectionProgress[]; writing: boolean }
  usage?: RunUsage | null
}

export const getRun = (id: string) => request<RunDetail>(`/runs/${id}`)

/** Multipart form, because the run can include PDF uploads. */
export const startRun = (form: FormData) =>
  request<{ run_id: string; status: RunStatus }>('/runs', { method: 'POST', body: form })

export const resumeRun = (id: string, answer: unknown) =>
  request(`/runs/${id}/resume`, { method: 'POST', body: json(answer) })

export const retryRun = (id: string) => request(`/runs/${id}/retry`, { method: 'POST' })

export const deleteRun = (id: string) => request<void>(`/runs/${id}`, { method: 'DELETE' })

export const publishRun = (id: string, platforms: string[], publishAsDraft: boolean) =>
  request<{ published: Publication[]; warnings: string[] }>(`/runs/${id}/publish`, {
    method: 'POST',
    body: json({ platforms, publish_as_draft: publishAsDraft }),
  })

  /** The finished blog as Markdown, for reading it in the app. */
export async function getRunMarkdown(id: string): Promise<string> {
  const response = await fetch(`${BASE}/runs/${id}/files/md`, {
    headers: { Authorization: `Bearer ${tokenStore.get() ?? ''}` },
  })
  if (!response.ok) throw new ApiError(response.status, 'Could not load the blog')
  return response.text()
}

/** Downloads need the login token, so fetch the file and hand it to the browser. */
export async function downloadFile(id: string, fmt: 'md' | 'html'): Promise<void> {
  const response = await fetch(`${BASE}/runs/${id}/files/${fmt}`, {
    headers: { Authorization: `Bearer ${tokenStore.get() ?? ''}` },
  })
  if (!response.ok) throw new ApiError(response.status, 'Download failed')
  const name =
    /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') ?? '')?.[1] ?? `blog.${fmt}`
  const url = URL.createObjectURL(await response.blob())
  const link = Object.assign(document.createElement('a'), { href: url, download: name })
  link.click()
  URL.revokeObjectURL(url)
}

// ---------- connected publishing accounts ----------

export type Integration = {
  platform: 'devto' | 'wordpress'
  account?: string
  url?: string
  username?: string
  connected_at: string
}

export const listIntegrations = () => request<Integration[]>('/me/integrations')

export const connectDevto = (apiKey: string) =>
  request<{ account: string }>('/me/integrations/devto', { method: 'PUT', body: json({ api_key: apiKey }) })

export const connectWordpress = (url: string, username: string, appPassword: string) =>
  request<{ account: string }>('/me/integrations/wordpress', {
    method: 'PUT',
    body: json({ url, username, app_password: appPassword }),
  })

export const disconnect = (platform: string) =>
  request<void>(`/me/integrations/${platform}`, { method: 'DELETE' })

// ---------- the user's own AI key ----------

export type AiProvider = 'anthropic' | 'gemini' | 'openai' | 'cerebras'
export type AiSettings =
  | { connected: false }
  | {
      connected: true
      provider: AiProvider
      provider_name: string
      model: string
      key_hint: string
      checked_at: string
    }

export const getAi = () => request<AiSettings>('/me/ai')

/** Text models the key can use, read live from the provider. No key: use the saved one. */
export const listAiModels = (provider: AiProvider, apiKey?: string) =>
  request<{ models: string[] }>('/me/ai/models', {
    method: 'POST',
    body: json({ provider, api_key: apiKey || null }),
  })

/** Checks the key and model with one tiny request, then saves them. */
export const saveAi = (provider: AiProvider, model: string, apiKey?: string) =>
  request<AiSettings>('/me/ai', { method: 'PUT', body: json({ provider, model, api_key: apiKey || null }) })

export const deleteAi = () => request<void>('/me/ai', { method: 'DELETE' })

// ---------- the user's own image model (optional) ----------

export type ImageProvider = 'gemini' | 'openai'

export type ImageSettings =
  | { connected: false }
  | {
      connected: true
      provider: ImageProvider
      provider_name: string
      model: string
      same_key: boolean
      key_hint: string
      checked_at: string
      /** set when it can't be used, e.g. it shared a writing key that was deleted */
      problem: string | null
    }

export const getImageAi = () => request<ImageSettings>('/me/ai/image')

export const listImageModels = (provider: ImageProvider, apiKey: string | undefined, sameKey: boolean) =>
  request<{ models: string[] }>('/me/ai/image/models', {
    method: 'POST',
    body: json({ provider, api_key: apiKey || null, same_key: sameKey }),
  })

/** Draws one small test picture to check the key and model, then saves them. */
export const saveImageAi = (provider: ImageProvider, model: string, apiKey: string | undefined, sameKey: boolean) =>
  request<ImageSettings>('/me/ai/image', {
    method: 'PUT',
    body: json({ provider, model, api_key: apiKey || null, same_key: sameKey }),
  })

export const deleteImageAi = () => request<void>('/me/ai/image', { method: 'DELETE' })