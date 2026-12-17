// The AI providers users can bring a key for.

type ProviderInfo = { id: string; name: string; site: string; keyPage: string }

export const WRITING_PROVIDERS: ProviderInfo[] = [
  { id: 'anthropic', name: 'Claude', site: 'platform.claude.com', keyPage: 'https://platform.claude.com/settings/keys' },
  { id: 'gemini', name: 'Google Gemini', site: 'aistudio.google.com', keyPage: 'https://aistudio.google.com/apikey' },
  { id: 'openai', name: 'OpenAI', site: 'platform.openai.com', keyPage: 'https://platform.openai.com/api-keys' },
  { id: 'cerebras', name: 'Cerebras', site: 'cloud.cerebras.ai', keyPage: 'https://cloud.cerebras.ai' },
]
export const IMAGE_PROVIDERS = WRITING_PROVIDERS.filter((p) => p.id === 'gemini' || p.id === 'openai')
/** "a Gemini key", "an OpenAI key" */
export const withArticle = (name: string) => `${/^[aeiou]/i.test(name) ? 'an' : 'a'} ${name}`
export const canDraw = (provider: string | undefined) => provider === 'gemini' || provider === 'openai'