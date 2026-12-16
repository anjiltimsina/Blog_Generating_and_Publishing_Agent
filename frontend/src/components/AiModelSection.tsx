// Accounts page: the user's own AI provider, key and model. Blogs are written on this key.
import { useEffect, useState, type FormEvent } from 'react'
import { deleteAi, getAi, listAiModels, saveAi, type AiProvider, type AiSettings } from '../lib/api'
import { Button, ErrorText, Spinner, inputClass } from './ui'

const PROVIDERS: { id: AiProvider; name: string; site: string; keyPage: string }[] = [
  { id: 'gemini', name: 'Google Gemini', site: 'aistudio.google.com', keyPage: 'https://aistudio.google.com/apikey' },
  { id: 'cerebras', name: 'Cerebras', site: 'cloud.cerebras.ai', keyPage: 'https://cloud.cerebras.ai' },
  { id: 'openai', name: 'OpenAI', site: 'platform.openai.com', keyPage: 'https://platform.openai.com/api-keys' },
]
const OTHER = '__other__'

const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

export function AiModelSection() {
  const [ai, setAi] = useState<AiSettings | null>(null)
  const [editing, setEditing] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    getAi()
      .then(setAi)
      .catch((e) => setError(e.message))
  }, [])

  const saved = (next: AiSettings) => {
    setAi(next)
    setEditing(false)
  }

  return (
    <section className="py-6">
      <div className="mb-5">
        <h2 className="font-serif text-2xl font-semibold">AI model</h2>
        <p className="mt-1 text-sm text-muted">
          Your blogs are written with your own key, so the model use is billed to your account with the provider.
        </p>
      </div>
      <ErrorText>{error}</ErrorText>
      {!ai && !error && <p className="text-sm text-muted">Loading…</p>}
      {ai?.connected && !editing && <Connected ai={ai} onChange={() => setEditing(true)} onDeleted={() => setAi({ connected: false })} />}
      {ai && (!ai.connected || editing) && (
        <AiForm current={ai.connected ? ai : null} onSaved={saved} onCancel={ai.connected ? () => setEditing(false) : undefined} />
      )}
    </section>
  )
}

function Connected({
  ai,
  onChange,
  onDeleted,
}: {
  ai: Extract<AiSettings, { connected: true }>
  onChange: () => void
  onDeleted: () => void
}) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function remove() {
    setBusy(true)
    setError('')
    try {
      await deleteAi()
      onDeleted()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete the key')
      setBusy(false)
    }
  }

  return (
    <div className="rounded-lg border border-accent/20 bg-accent-soft px-5 py-4">
      <div className="flex flex-wrap items-center gap-4">
        <div className="min-w-0 flex-1 text-sm">
          <p>
            <span className="font-medium text-accent">Connected</span>
            <span className="text-ink">
              {' '}
              · {ai.provider_name} · <span className="font-mono text-[13px]">{ai.model}</span>
            </span>
          </p>
          <p className="mt-1 text-muted">
            Key ending <span className="font-mono">••••{ai.key_hint}</span> · checked {formatDate(ai.checked_at)}
          </p>
        </div>
        {!confirming && (
          <div className="flex gap-2">
            <Button variant="secondary" onClick={onChange}>
              Change
            </Button>
            <Button variant="danger" onClick={() => setConfirming(true)}>
              Delete key
            </Button>
          </div>
        )}
      </div>
      {confirming && (
        <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-accent/15 pt-4 text-sm">
          <span className="font-medium">Delete your key?</span>
          <span className="text-faint">It is removed from Blog Agent at once. New blogs need a key again.</span>
          <div className="flex w-full gap-2 sm:ml-auto sm:w-auto">
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button variant="destructive" disabled={busy} onClick={remove}>
              {busy ? 'Deleting…' : 'Delete key'}
            </Button>
          </div>
        </div>
      )}
      <ErrorText>{error}</ErrorText>
    </div>
  )
}

function AiForm({
  current,
  onSaved,
  onCancel,
}: {
  current: Extract<AiSettings, { connected: true }> | null
  onSaved: (ai: AiSettings) => void
  onCancel?: () => void
}) {
  const [provider, setProvider] = useState<AiProvider>(current?.provider ?? 'gemini')
  const [key, setKey] = useState('')
  const [models, setModels] = useState<string[] | null>(null)
  const [choice, setChoice] = useState(current?.model ?? '')
  const [other, setOther] = useState('')
  const [loadingModels, setLoadingModels] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // the saved key can be reused only with its own provider
  const canReuseKey = !!current && current.provider === provider
  const haveKey = key.trim().length > 0 || canReuseKey
  const model = choice === OTHER ? other.trim() : choice
  const info = PROVIDERS.find((p) => p.id === provider)!

  function pickProvider(id: AiProvider) {
    if (id === provider) return
    setProvider(id)
    setModels(null)
    setChoice(id === current?.provider ? current.model : '')
    setError('')
  }

  async function loadModels() {
    setError('')
    setLoadingModels(true)
    try {
      const { models } = await listAiModels(provider, key.trim())
      setModels(models)
      if (!models.includes(choice) && choice !== OTHER) setChoice(models.length ? '' : OTHER)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load models')
      setModels(null)
    } finally {
      setLoadingModels(false)
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      onSaved(await saveAi(provider, model, key.trim()))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save')
    } finally {
      setBusy(false)
    }
  }

  // the saved model keeps showing in the list even before the list is loaded
  const options = models ?? (choice && choice !== OTHER ? [choice] : [])

  return (
    <form onSubmit={submit} className="space-y-6 rounded-lg border border-line bg-surface p-5">
      <fieldset>
        <legend className="mb-2 text-sm font-medium">Provider</legend>
        <div className="grid gap-3 sm:grid-cols-3">
          {PROVIDERS.map((p) => {
            const on = p.id === provider
            return (
              <button
                type="button"
                key={p.id}
                onClick={() => pickProvider(p.id)}
                aria-pressed={on}
                className={`rounded-md border px-4 py-3 text-left transition-colors ${
                  on ? 'border-accent bg-white ring-2 ring-accent/15' : 'border-line-strong bg-white/60 hover:bg-white'
                }`}
              >
                <span className={`block text-sm font-medium ${on ? 'text-accent' : 'text-ink'}`}>{p.name}</span>
                <span className="block text-xs text-faint">{p.site}</span>
              </button>
            )
          })}
        </div>
      </fieldset>

      <label className="block space-y-1.5 text-sm font-medium">
        <span>API key</span>
        <input
          type="password"
          autoComplete="off"
          value={key}
          placeholder={canReuseKey ? `Saved key ending ${current!.key_hint}. Leave empty to keep it.` : ''}
          onChange={(e) => {
            setKey(e.target.value)
            setModels(null)
          }}
          className={inputClass}
        />
        <span className="block text-xs font-normal text-faint">
          Checked before saving, stored encrypted, never shown again.{' '}
          <a href={info.keyPage} target="_blank" rel="noreferrer" className="underline">
            Get a {info.name} key
          </a>
        </span>
      </label>

      <div className="space-y-1.5 text-sm">
        <div className="flex items-center justify-between gap-3">
          <label htmlFor="ai-model" className="font-medium">
            Model
          </label>
          <Button type="button" variant="ghost" size="sm" disabled={!haveKey || loadingModels} onClick={loadModels}>
            {loadingModels ? <Spinner className="h-3 w-3" /> : null}
            {models ? 'Reload list' : 'Load models'}
          </Button>
        </div>
        <select
          id="ai-model"
          value={choice}
          onChange={(e) => setChoice(e.target.value)}
          className={inputClass}
          disabled={!haveKey}
        >
          <option value="" disabled>
            {haveKey ? (models ? 'Choose a model' : 'Load the list, or choose Other') : 'Enter your key first'}
          </option>
          {options.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
          <option value={OTHER}>Other (type a model ID)</option>
        </select>
        {choice === OTHER && (
          <input
            value={other}
            onChange={(e) => setOther(e.target.value)}
            placeholder="Model ID, for example gemini-3.6-flash"
            className={`${inputClass} mt-2 font-mono`}
            maxLength={200}
          />
        )}
        <p className="text-xs text-faint">Loaded from your provider with your key. Choose Other to type a model ID.</p>
      </div>

      <ErrorText>{error}</ErrorText>
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={busy || !haveKey || !model}>{busy ? 'Testing…' : 'Test and save'}</Button>
        {onCancel && (
          <Button type="button" variant="ghost" onClick={onCancel} disabled={busy}>
            Cancel
          </Button>
        )}
        <span className="text-xs text-faint">Sends one tiny request to check the key and model.</span>
      </div>
    </form>
  )
}