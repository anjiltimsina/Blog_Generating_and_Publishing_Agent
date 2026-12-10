import { useRef, useState } from 'react'
import { Button, Card, inputClass } from '../ui'

type Props = {
  markdown: string
  html: string
  score: number
  issues: string[]
  belowBar: boolean
  notice: string
  onAnswer: (answer: unknown) => Promise<void>
}

/** Read the draft, then approve it or ask for changes (whole draft, or a selected part). */
export function ReviewStep({ markdown, html, score, issues, belowBar, notice, onAnswer }: Props) {
  const [view, setView] = useState<'preview' | 'markdown'>('preview')
  const [selected, setSelected] = useState('')
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const source = useRef<HTMLTextAreaElement>(null)

  function captureSelection() {
    const el = source.current
    if (el) setSelected(el.value.slice(el.selectionStart, el.selectionEnd).trim())
  }

  async function send(answer: unknown) {
    setBusy(true)
    await onAnswer(answer).finally(() => setBusy(false))
  }

  return (
    <Card title="Review the draft">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span
          className={`rounded-full px-2 py-0.5 font-medium ${belowBar ? 'bg-amber-100 text-amber-800' : 'bg-green-100 text-green-800'}`}
        >
          Quality score {score.toFixed(2)}
        </span>
        {notice && <span className="text-slate-600">{notice}</span>}
      </div>
      {issues.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">
          {issues.map((issue) => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      )}

      <div className="flex gap-1">
        {(['preview', 'markdown'] as const).map((v) => (
          <button
            key={v}
            type="button"
            onClick={() => setView(v)}
            className={`rounded-md px-3 py-1 text-sm ${view === v ? 'bg-slate-900 text-white' : 'bg-slate-100'}`}
          >
            {v === 'preview' ? 'Preview' : 'Markdown (select text to edit a part)'}
          </button>
        ))}
      </div>

      {view === 'preview' ? (
        // sandbox: the draft is model-written HTML, so it may not run scripts or reach this page
        <iframe
          title="Draft preview"
          sandbox=""
          srcDoc={`<style>body{font-family:system-ui,sans-serif;line-height:1.6;max-width:70ch;margin:1rem auto;padding:0 1rem;color:#0f172a}img{max-width:100%}.image-placeholder{border:2px dashed #cbd5e1;padding:1rem;color:#64748b}</style>${html}`}
          className="h-[32rem] w-full rounded-lg border border-slate-200"
        />
      ) : (
        <textarea
          ref={source}
          readOnly
          value={markdown}
          onSelect={captureSelection}
          onMouseUp={captureSelection}
          onKeyUp={captureSelection}
          className="h-[32rem] w-full rounded-lg border border-slate-200 p-3 font-mono text-sm"
        />
      )}

      {selected && (
        <p className="rounded-md bg-amber-50 p-2 text-sm">
          <span className="font-medium">Selected:</span> “
          {selected.length > 200 ? `${selected.slice(0, 200)}…` : selected}”{' '}
          <button type="button" className="underline" onClick={() => setSelected('')}>
            clear
          </button>
        </p>
      )}

      <label className="block text-sm">
        {selected ? 'What should change in the selected part?' : 'What should change? (leave empty to approve)'}
        <textarea rows={3} value={comment} onChange={(e) => setComment(e.target.value)} className={inputClass} />
      </label>

      <div className="flex gap-2">
        <Button disabled={busy} onClick={() => send({ action: 'approve' })}>
          Approve draft
        </Button>
        <Button
          variant="secondary"
          disabled={busy || !comment.trim()}
          onClick={() =>
            send(
              selected
                ? { action: 'edit_selection', selected_text: selected, comment: comment.trim() }
                : { action: 'edit_prompt', comment: comment.trim() },
            )
          }
        >
          {selected ? 'Rewrite selected part' : 'Request changes'}
        </Button>
      </div>
    </Card>
  )
}