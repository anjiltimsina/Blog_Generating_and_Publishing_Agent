import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { connectDevto, connectWordpress, disconnect, listIntegrations, type Integration } from '../lib/api'
import { Button, ErrorText, PageTitle, inputClass } from '../components/ui'
import { AiModelSection } from '../components/AiModelSection'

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

  if (!items) return error ? <ErrorText>{error}</ErrorText> : <p className="text-muted">Loading…</p>

  return (
    <div className="mx-auto max-w-3xl">
      <PageTitle
        eyebrow="Settings"
        title="Accounts"
        subtitle="Your AI key writes the blogs; your publishing accounts post them. Keys are checked before they are saved, stored encrypted, never shown again, and you can delete them at any time."
      />
      <div className="border-t border-line">
        <AiModelSection />
      </div>
      <h2 className="mt-6 border-t border-line pt-8 font-serif text-3xl font-semibold">Publishing</h2>
      <ErrorText>{error}</ErrorText>
      <div className="divide-y divide-line border-b border-line">
        <Platform
          name="dev.to"
          about="Posts go to your dev.to dashboard."
          connected={find('devto')}
          onDisconnect={() => remove('devto')}
        >
          <DevtoForm onDone={load} />
        </Platform>
        <Platform
          name="WordPress"
          about="Any self-hosted or hosted WordPress site with the REST API."
          connected={find('wordpress')}
          onDisconnect={() => remove('wordpress')}
        >
          <WordpressForm onDone={load} />
        </Platform>
      </div>
    </div>
  )
}

/** Shows the connected account, or the form to connect one. */
function Platform(props: {
  name: string
  about: string
  connected?: Integration
  onDisconnect: () => void
  children: ReactNode
}) {
  const { name, about, connected, onDisconnect, children } = props
  const [open, setOpen] = useState(false)
  return (
    <section className="py-6">
      <div className="flex flex-wrap items-center gap-4">
        <div className="min-w-0 flex-1">
          <h2 className="font-serif text-2xl font-semibold">{name}</h2>
          {connected ? (
            <p className="mt-1 text-sm text-muted">
              <span className="font-medium text-accent">Connected</span> as {connected.account}
              {connected.url && <span className="text-faint"> · {connected.url}</span>}
            </p>
          ) : (
            <p className="mt-1 text-sm text-muted">{about}</p>
          )}
        </div>
        {connected ? (
          <Button variant="danger" onClick={onDisconnect}>
            Disconnect
          </Button>
        ) : (
          <Button variant="secondary" onClick={() => setOpen((o) => !o)}>
            {open ? 'Cancel' : 'Connect'}
          </Button>
        )}
      </div>
      {!connected && open && <div className="mt-5 rounded-lg border border-line bg-surface p-5">{children}</div>}
    </section>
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

const labelClass = 'block space-y-1.5 text-sm font-medium'

function DevtoForm({ onDone }: { onDone: () => void }) {
  const [key, setKey] = useState('')
  const { submit, error, busy } = useSubmit(() => connectDevto(key.trim()), onDone)
  return (
    <form onSubmit={submit} className="space-y-4">
      <label className={labelClass}>
        <span>API key</span>
        <input type="password" required autoComplete="off" value={key} onChange={(e) => setKey(e.target.value)} className={inputClass} />
      </label>
      <p className="text-xs text-faint">On dev.to: Settings, then Extensions, then DEV Community API Keys.</p>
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
    <form onSubmit={submit} className="space-y-4">
      <label className={labelClass}>
        <span>Site address</span>
        <input type="url" required placeholder="https://myblog.com" value={url} onChange={(e) => setUrl(e.target.value)} className={inputClass} />
      </label>
      <label className={labelClass}>
        <span>Username</span>
        <input required value={username} onChange={(e) => setUsername(e.target.value)} className={inputClass} />
      </label>
      <label className={labelClass}>
        <span>Application password</span>
        <input
          type="password"
          required
          autoComplete="off"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className={inputClass}
        />
      </label>
      <p className="text-xs text-faint">
        Not your login password. Create one in WordPress under Users, Profile, Application Passwords. The site must be
        public and use https.
      </p>
      <ErrorText>{error}</ErrorText>
      <Button disabled={busy}>{busy ? 'Checking…' : 'Connect WordPress'}</Button>
    </form>
  )
}