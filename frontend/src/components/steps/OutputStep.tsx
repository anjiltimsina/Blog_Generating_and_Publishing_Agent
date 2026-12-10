import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Button, Card, inputClass } from '../ui'

type Props = {
  title: string
  description: string
  platforms: string[]
  onAnswer: (answer: unknown) => Promise<void>
}

const NAMES: Record<string, string> = { devto: 'dev.to', wordpress: 'WordPress' }

/** Final title and description, and where to publish (nothing ticked = download only). */
export function OutputStep({ title, description, platforms, onAnswer }: Props) {
  const [t, setT] = useState(title)
  const [d, setD] = useState(description)
  const [chosen, setChosen] = useState<string[]>([])
  const [draft, setDraft] = useState(true)
  const [busy, setBusy] = useState(false)

  const toggle = (p: string) =>
    setChosen((all) => (all.includes(p) ? all.filter((x) => x !== p) : [...all, p]))

  async function finish() {
    setBusy(true)
    await onAnswer({
      title: t.trim(),
      description: d.trim(),
      platforms: chosen,
      publish_as_draft: draft,
    }).finally(() => setBusy(false))
  }

  return (
    <Card title="Title and publishing">
      <label className="block text-sm">
        Title
        <input value={t} onChange={(e) => setT(e.target.value)} className={inputClass} />
      </label>
      <label className="block text-sm">
        Description
        <textarea rows={2} value={d} onChange={(e) => setD(e.target.value)} className={inputClass} />
      </label>

      <fieldset className="space-y-2 text-sm">
        <legend className="font-medium">Publish to</legend>
        {platforms.length === 0 && (
          <p className="text-slate-600">
            No accounts connected, so the blog will be ready to download.{' '}
            <Link to="/accounts" className="underline">
              Connect dev.to or WordPress
            </Link>
          </p>
        )}
        {platforms.map((p) => (
          <label key={p} className="flex items-center gap-2">
            <input type="checkbox" checked={chosen.includes(p)} onChange={() => toggle(p)} />
            {NAMES[p] ?? p}
          </label>
        ))}
        {chosen.length > 0 && (
          <label className="flex items-center gap-2 pt-2">
            <input type="checkbox" checked={draft} onChange={(e) => setDraft(e.target.checked)} />
            Save as draft (untick to publish live)
          </label>
        )}
      </fieldset>

      <Button onClick={finish} disabled={busy || !t.trim()}>
        {busy ? 'Finishing…' : chosen.length ? 'Finish and publish' : 'Finish (download only)'}
      </Button>
    </Card>
  )
}