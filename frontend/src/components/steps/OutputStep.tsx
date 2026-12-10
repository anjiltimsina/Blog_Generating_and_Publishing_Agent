import { useState } from 'react'
import { Link } from 'react-router-dom'
import { PLATFORMS } from '../../lib/platforms'
import { CheckIcon } from '../icons'
import { Button, Field, Section, inputClass } from '../ui'

type Props = {
  title: string
  description: string
  platforms: string[]
  onAnswer: (answer: unknown) => Promise<void>
}

const TITLE_LIMIT = 128 // dev.to refuses longer titles

/** Final title and description, and where to publish (nothing chosen = download only). */
export function OutputStep({ title, description, platforms, onAnswer }: Props) {
  const [t, setT] = useState(title)
  const [d, setD] = useState(description)
  const [chosen, setChosen] = useState<string[]>([])
  const [draft, setDraft] = useState(true)
  const [busy, setBusy] = useState(false)

  const tooLong = t.trim().length > TITLE_LIMIT
  const toggle = (p: string) => setChosen((all) => (all.includes(p) ? all.filter((x) => x !== p) : [...all, p]))

  async function finish() {
    setBusy(true)
    await onAnswer({ title: t.trim(), description: d.trim(), platforms: chosen, publish_as_draft: draft }).finally(() =>
      setBusy(false),
    )
  }

  return (
    <Section title="Title and publishing">
      <div className="border-t border-line">
        <Field label="Title" hint={`At most ${TITLE_LIMIT} characters.`}>
          <input value={t} onChange={(e) => setT(e.target.value)} className={`${inputClass} font-serif text-lg`} />
          <p className={`mt-1.5 text-right text-xs ${tooLong ? 'font-medium text-mark-remove' : 'text-faint'}`}>
            {tooLong ? 'Too long: shorten the title. ' : ''}
            {t.trim().length} / {TITLE_LIMIT}
          </p>
        </Field>
        <Field label="Description" hint="Shown in previews and search results.">
          <textarea rows={2} value={d} onChange={(e) => setD(e.target.value)} className={inputClass} />
        </Field>
        <Field label="Publish to" hint="Leave empty to only download.">
          {platforms.length === 0 ? (
            <p className="text-sm text-muted">
              No accounts connected.{' '}
              <Link to="/accounts" className="font-medium text-accent hover:underline">
                Connect dev.to or WordPress
              </Link>
            </p>
          ) : (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-2">
                {platforms.map((p) => {
                  const on = chosen.includes(p)
                  return (
                    <button
                      type="button"
                      key={p}
                      onClick={() => toggle(p)}
                      aria-pressed={on}
                      className={`inline-flex h-10 items-center gap-2 rounded-md border px-4 text-sm transition-colors ${
                        on ? 'border-accent bg-accent-soft font-medium' : 'border-line-strong bg-surface hover:bg-paper'
                      }`}
                    >
                      <span
                        className={`flex h-4 w-4 items-center justify-center rounded border ${
                          on ? 'border-accent bg-accent text-white' : 'border-line-strong'
                        }`}
                      >
                        {on && <CheckIcon className="h-3 w-3" />}
                      </span>
                      {PLATFORMS[p]?.name ?? p}
                    </button>
                  )
                })}
              </div>
              {chosen.length > 0 && (
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={draft} onChange={(e) => setDraft(e.target.checked)} className="accent-accent" />
                  Save as a draft I can check first
                </label>
              )}
            </div>
          )}
        </Field>
      </div>

        <Button onClick={finish} disabled={busy || !t.trim() || tooLong}>
        {busy ? 'Finishing…' : chosen.length ? (draft ? 'Finish and save drafts' : 'Finish and publish') : 'Finish'}
      </Button>
    </Section>
  )
}