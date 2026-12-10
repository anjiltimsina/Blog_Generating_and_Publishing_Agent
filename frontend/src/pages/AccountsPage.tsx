import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { connectDevto, connectWordpress, disconnect, listIntegrations, type Integration } from '../lib/api'
import { Button, Card, ErrorText, inputClass } from '../components/ui'

export function AccountsPage() {
  const [items, setItems] = useState<Integration[] | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(
    () =>
      listIntegrations()
        .then(setItems)
        .catch((e) => setError(e.message)),
    [],
  )
  useEffect(() => {
    load()
  }, [load])

  const find = (platform: string) => items?.find((i) => i.platform === platform)

  async function remove(platform: string) {
    setError('')
    try {
      await disconnect(platform)
      await load()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not disconnect')
    }
  }

  if (!items) return error ? <ErrorText>{error}</ErrorText> : <p className="text-slate-500">Loading…</p>

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Publishing accounts</h1>
        <p className="mt-1 text-sm text-slate-600">
          Connect your own accounts so finished blogs can be posted for you. Keys are tested before they are saved,
          stored encrypted, and never shown again.
        </p>
      </div>
      <ErrorText>{error}</ErrorText>

      <Platform name="dev.to" connected={find('devto')} onDisconnect={() => remove('devto')}>
        <DevtoForm onDone={load} />
      </Platform>
      <Platform name="WordPress" connected={find('wordpress')} onDisconnect={() => remove('wordpress')}>
        <WordpressForm onDone={load} />
      </Platform>
    </div>
  )
}

/** Shows the connected account, or the form to connect one. */
function Platform(props: {
  name: string
  connected?: Integration
  onDisconnect: () => void
  children: ReactNode
}) {
  const { name, connected, onDisconnect, children } = props
  return (
    <Card title={name}>
      {connected ? (
        <div className="flex items-center gap-3 text-sm">
          <span className="rounded-full bg-green-100 px-2 py-0.5 font-medium text-green-800">Connected</span>
          <span className="flex-1 text-slate-700">
            {connected.account}
            {connected.url && <span className="text-slate-500"> · {connected.url}</span>}
          </span>
          <Button variant="secondary" onClick={onDisconnect}>
            Disconnect
          </Button>
        </div>
      ) : (
        children
      )}
    </Card>
  )
}

function useSubmit(action: () => Promise<unknown>, onDone: () => void) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await action()
      onDone()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not connect')
    } finally {
      setBusy(false)
    }
  }
  return { submit, error, busy }
}

function DevtoForm({ onDone }: { onDone: () => void }) {
  const [key, setKey] = useState('')
  const { submit, error, busy } = useSubmit(() => connectDevto(key.trim()), onDone)
  return (
    <form onSubmit={submit} className="space-y-3">
      <label className="block text-sm">
        API key
        <input
          type="password"
          required
          autoComplete="off"
          value={key}
          onChange={(e) => setKey(e.target.value)}
          className={inputClass}
        />
      </label>
      <p className="text-xs text-slate-500">dev.to → Settings → Extensions → DEV Community API Keys.</p>
      <ErrorText>{error}</ErrorText>
      <Button disabled={busy}>{busy ? 'Checking…' : 'Connect dev.to'}</Button>
    </form>
  )
}

function WordpressForm({ onDone }: { onDone: () => void }) {
  const [url, setUrl] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const { submit, error, busy } = useSubmit(
    () => connectWordpress(url.trim(), username.trim(), password.trim()),
    onDone,
  )
  return (
    <form onSubmit={submit} className="space-y-3">
      <label className="block text-sm">
        Site URL
        <input
          type="url"
          required
          placeholder="https://myblog.com"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          className={inputClass}
        />
      </label>
      <label className="block text-sm">
        Username
        <input required value={username} onChange={(e) => setUsername(e.target.value)} className={inputClass} />
      </label>
      <label className="block text-sm">
        Application password
        <input
          type="password"
          required
          autoComplete="off"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className={inputClass}
        />
      </label>
      <p className="text-xs text-slate-500">
        Not your login password: create one in WordPress under Users → Profile → Application Passwords. The site
        must be public and use https.
      </p>
      <ErrorText>{error}</ErrorText>
      <Button disabled={busy}>{busy ? 'Checking…' : 'Connect WordPress'}</Button>
    </form>
  )
}