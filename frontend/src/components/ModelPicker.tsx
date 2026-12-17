// Pick a provider, paste a key, choose a model. Used for the writing model and the image
// model, on Accounts, in the welcome steps and on New blog. The model list loads by itself
// from the provider as soon as there is a key.
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import {
  listAiModels,
  listImageModels,
  saveAi,
  saveImageAi,
  type AiProvider,
  type AiSettings,
  type ImageProvider,
  type ImageSettings,
} from '../lib/api'
import { IMAGE_PROVIDERS, WRITING_PROVIDERS, canDraw, withArticle } from '../lib/providers'
import { Button, ErrorText, Spinner, inputClass } from './ui'

type Connected<T> = Extract<T, { connected: true }>

type CommonProps = {
  /** smaller layout: key and model side by side, no hints */
  compact?: boolean
  saveLabel?: string
  /** shown above the buttons (e.g. an extra option) */
  extra?: ReactNode
  /** shown next to the save button (e.g. "Cancel", "Do this later") */
  actions?: ReactNode
  onProviderChange?: (provider: string) => void
}

type Props =
  | (CommonProps & { kind: 'writing'; current: Connected<AiSettings> | null; onSaved: (s: AiSettings) => void })
  | (CommonProps & {
      kind: 'image'
      current: Connected<ImageSettings> | null
      onSaved: (s: ImageSettings) => void
      /** the saved writing key's provider: "same key" is offered only when it can draw */
      writingProvider?: string
      /** start with "same key" ticked and this provider chosen (welcome step) */
      preferSameKey?: boolean
    })

export function ModelPicker(props: Props) {
  const { kind, current, compact } = props
  const providers = kind === 'image' ? IMAGE_PROVIDERS : WRITING_PROVIDERS
  const writingProvider = kind === 'image' ? props.writingProvider : undefined
  const startProvider =
    current?.provider ??
    (kind === 'image' && props.preferSameKey && canDraw(writingProvider) ? writingProvider! : providers[0].id)

  const [provider, setProvider] = useState(startProvider)
  const [key, setKey] = useState('')
  const [sameKey, setSameKey] = useState(
    kind === 'image' && (current ? current.same_key : !!props.preferSameKey && canDraw(writingProvider)),
  )
  const [loaded, setLoaded] = useState<string[] | null>(null)
  const [model, setModel] = useState(current?.model ?? '')
  const [typing, setTyping] = useState(false)
  const [loading, setLoading] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const sameKeyPossible = kind === 'image' && writingProvider === provider
  const useSameKey = sameKey && sameKeyPossible
  // the saved key can be reused with its own provider (and, for images, its own key mode)
  const canReuseKey =
    !!current && current.provider === provider && (kind === 'writing' || !(current as Connected<ImageSettings>).same_key)
  const typedKey = key.trim()
  const haveKey = useSameKey || typedKey.length >= 8 || (canReuseKey && !typedKey)
  const info = providers.find((p) => p.id === provider)!
  const models = haveKey ? loaded : null // a list only makes sense while there is a key

  // load the model list once there is a key; wait a moment while the key is being typed
  const request = useRef(0)
  useEffect(() => {
    if (!haveKey) return
    const id = ++request.current
    const timer = setTimeout(async () => {
      setLoading(true)
      setError('')
      try {
        const { models } =
          kind === 'image'
            ? await listImageModels(provider as ImageProvider, useSameKey ? undefined : typedKey, useSameKey)
            : await listAiModels(provider as AiProvider, typedKey)
        if (id !== request.current) return
        setLoaded(models)
        setModel((m) => (m && models.includes(m) ? m : (models[0] ?? '')))
        if (!models.length) setTyping(true)
      } catch (e) {
        if (id !== request.current) return
        setLoaded(null)
        setError(e instanceof Error ? e.message : 'Could not load the models')
      } finally {
        if (id === request.current) setLoading(false)
      }
    }, typedKey ? 600 : 0)
    return () => clearTimeout(timer)
  }, [kind, provider, typedKey, useSameKey, haveKey])

  function pick(id: string) {
    if (id === provider) return
    setProvider(id)
    setLoaded(null)
    setModel(id === current?.provider ? current.model : '')
    setError('')
    props.onProviderChange?.(id)
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (props.kind === 'image') {
        props.onSaved(await saveImageAi(provider as ImageProvider, model.trim(), useSameKey ? undefined : typedKey, useSameKey))
      } else {
        props.onSaved(await saveAi(provider as AiProvider, model.trim(), typedKey))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save')
    } finally {
      setBusy(false)
    }
  }

  const keyPlaceholder = canReuseKey ? `Saved key ending ${current!.key_hint}. Leave empty to keep it.` : 'Paste your API key'
  const keyField = (
    <input
      type="password"
      autoComplete="off"
      aria-label="API key"
      value={key}
      placeholder={keyPlaceholder}
      onChange={(e) => setKey(e.target.value)}
      className={inputClass}
    />
  )
  const modelField = typing ? (
    <input
      aria-label="Model ID"
      value={model}
      onChange={(e) => setModel(e.target.value)}
      placeholder={kind === 'image' ? 'Image model ID' : 'Model ID'}
      maxLength={200}
      className={`${inputClass} font-mono`}
    />
  ) : (
    <div className="relative">
      <select
        aria-label="Model"
        value={model}
        onChange={(e) => setModel(e.target.value)}
        disabled={!models?.length}
        className={inputClass}
      >
        {!models?.length && <option value="">{loading ? 'Loading models…' : haveKey ? 'No models listed' : 'Enter your key first'}</option>}
        {models?.map((m) => (
          <option key={m} value={m}>
            {m}
          </option>
        ))}
      </select>
      {loading && <Spinner className="absolute right-9 top-3 h-4 w-4" />}
    </div>
  )
  const modelHint = (
    <span className="text-xs text-faint">
      {models ? `${models.length} model${models.length === 1 ? '' : 's'} available to your key. ` : `Listed by ${info.name} once you paste your key. `}
      <button type="button" onClick={() => setTyping((t) => !t)} className="text-accent underline">
        {typing ? 'Choose from the list' : 'Type a model ID instead'}
      </button>
    </span>
  )

  return (
    <form onSubmit={submit} className={compact ? 'space-y-4' : 'space-y-6'}>
      <fieldset>
        {!compact && <legend className="mb-2 text-sm font-medium">Provider</legend>}
        <div className={`grid gap-3 ${providers.length > 2 ? 'grid-cols-2 sm:grid-cols-4' : 'grid-cols-2'}`}>
          {providers.map((p) => {
            const on = p.id === provider
            return (
              <button
                type="button"
                key={p.id}
                onClick={() => pick(p.id)}
                aria-pressed={on}
                className={`rounded-md border px-4 py-3 text-left transition-colors ${
                  on ? 'border-accent bg-accent-soft ring-2 ring-accent/15' : 'border-line-strong bg-white/60 hover:bg-white'
                }`}
              >
                <span className={`block text-sm font-medium ${on ? 'text-accent' : 'text-ink'}`}>{p.name}</span>
                <span className="block text-xs text-faint">{p.site}</span>
              </button>
            )
          })}
        </div>
      </fieldset>

      {kind === 'image' && (
        <label className={`flex items-start gap-3 text-sm ${sameKeyPossible ? 'text-ink' : 'text-faint'}`}>
          <input
            type="checkbox"
            checked={useSameKey}
            disabled={!sameKeyPossible}
            onChange={(e) => setSameKey(e.target.checked)}
            className="mt-0.5 accent-accent"
          />
          <span>
            Use the same key as writing
            <span className="block text-xs text-faint">
              {sameKeyPossible
                ? `Your writing key is ${withArticle(info.name)} key, so it can draw too.`
                : `Your writing key isn't ${withArticle(info.name)} key, so add ${withArticle(info.name)} key here.`}
            </span>
          </span>
        </label>
      )}

      {compact ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {!useSameKey && keyField}
          <div className={useSameKey ? 'sm:col-span-2' : ''}>{modelField}</div>
          <div className="sm:col-span-2">{modelHint}</div>
        </div>
      ) : (
        <>
          {!useSameKey && (
            <label className="block space-y-1.5 text-sm font-medium">
              <span>{kind === 'image' ? 'Image API key' : 'API key'}</span>
              {keyField}
              <span className="block text-xs font-normal text-faint">
                Checked before saving, stored encrypted, never shown again.{' '}
                <a href={info.keyPage} target="_blank" rel="noreferrer" className="underline">
                  Get {withArticle(info.name)} key
                </a>
              </span>
            </label>
          )}
          <div className="space-y-1.5 text-sm">
            <span className="block font-medium">{kind === 'image' ? 'Image model' : 'Model'}</span>
            {modelField}
            {modelHint}
          </div>
        </>
      )}

      {props.extra}
      <ErrorText>{error}</ErrorText>
      <div className="flex flex-wrap items-center gap-3">
        <Button disabled={busy || !haveKey || !model.trim()}>
          {busy ? (kind === 'image' ? 'Drawing a test picture…' : 'Testing…') : (props.saveLabel ?? 'Test and save')}
        </Button>
        {props.actions}
        {!compact && (
          <span className="text-xs text-faint">
            {kind === 'image'
              ? 'Draws one small test picture (billed to your key, a few cents) to check the key and model.'
              : 'Sends one tiny request to check the key and model.'}
          </span>
        )}
      </div>
    </form>
  )
}