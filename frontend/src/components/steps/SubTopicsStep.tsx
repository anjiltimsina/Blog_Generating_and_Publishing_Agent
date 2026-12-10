import { useState } from 'react'
import type { SubTopic } from '../../lib/api'
import { Button, Card, inputClass } from '../ui'

type Props = {
  subTopics: SubTopic[]
  onAnswer: (answer: unknown) => Promise<void>
}

/** Approve the planned sections as they are, or edit / add / remove them first. */
export function SubTopicsStep({ subTopics, onAnswer }: Props) {
  const [items, setItems] = useState(() =>
    subTopics.map((t) => ({ title: t.title, description: t.description, keywords: t.keywords.join(', ') })),
  )
  const [edited, setEdited] = useState(false)
  const [busy, setBusy] = useState(false)

  function change(i: number, field: 'title' | 'description' | 'keywords', value: string) {
    setEdited(true)
    setItems((all) => all.map((item, j) => (j === i ? { ...item, [field]: value } : item)))
  }

  async function approve() {
    setBusy(true)
    const answer = edited
      ? {
          approved: true,
          sub_topics: items
            .filter((t) => t.title.trim())
            .map((t) => ({
              title: t.title.trim(),
              description: t.description.trim(),
              keywords: t.keywords.split(',').map((k) => k.trim()).filter(Boolean),
            })),
        }
      : { approved: true }
    await onAnswer(answer).finally(() => setBusy(false))
  }

  return (
    <Card title="Check the sections">
      <p className="text-sm text-slate-600">
        Each section is researched separately. Edit, add or remove sections, then approve.
      </p>
      <ol className="space-y-4">
        {items.map((item, i) => (
          <li key={i} className="space-y-2 rounded-lg border border-slate-200 p-3">
            <div className="flex gap-2">
              <input
                value={item.title}
                onChange={(e) => change(i, 'title', e.target.value)}
                className={`${inputClass} mt-0 font-medium`}
                placeholder="Section title"
              />
              <Button
                type="button"
                variant="secondary"
                onClick={() => {
                  setEdited(true)
                  setItems((all) => all.filter((_, j) => j !== i))
                }}
              >
                Remove
              </Button>
            </div>
            <textarea
              rows={2}
              value={item.description}
              onChange={(e) => change(i, 'description', e.target.value)}
              className={inputClass}
              placeholder="What this section covers"
            />
            <input
              value={item.keywords}
              onChange={(e) => change(i, 'keywords', e.target.value)}
              className={inputClass}
              placeholder="Keywords for this section (optional, comma separated)"
            />
          </li>
        ))}
      </ol>
      <div className="flex gap-2">
        <Button
          type="button"
          variant="secondary"
          disabled={items.length >= 10}
          onClick={() => {
            setEdited(true)
            setItems((all) => [...all, { title: '', description: '', keywords: '' }])
          }}
        >
          Add section
        </Button>
        <Button onClick={approve} disabled={busy || !items.some((t) => t.title.trim())}>
          {busy ? 'Sending…' : edited ? 'Approve edited sections' : 'Approve'}
        </Button>
      </div>
    </Card>
  )
}