import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import DOMPurify from 'dompurify'
import { XIcon } from '../icons'
import { Button, Eyebrow, Notice, inputClass } from '../ui'

type Props = {
  html: string
  score: number
  issues: string[]
  belowBar: boolean
  notice: string
  onAnswer: (answer: unknown) => Promise<void>
}

/** Each colour is a kind of change, so a circle alone is already an instruction. */
const MARKS = {
  rewrite: { label: 'Rewrite', color: 'var(--color-mark-rewrite)', ask: 'Rewrite this passage so it is clearer and stronger.' },
  expand: { label: 'Expand', color: 'var(--color-mark-expand)', ask: 'Expand this with more detail from the research notes.' },
  cite: { label: 'Add a source', color: 'var(--color-mark-cite)', ask: 'Support this with a citation from the sources, or soften the claim if none supports it.' },
  remove: { label: 'Remove', color: 'var(--color-mark-remove)', ask: 'Remove this passage and smooth the text around it.' },
} as const
type MarkType = keyof typeof MARKS

type Mark = { id: number; type: MarkType; text: string; note: string; range: Range }
type Box = { left: number; top: number; width: number; height: number }

const MAX_MARKS = 10 // the backend accepts at most 10 per round

// the draft is model-written HTML: strip anything active, and open links in a new tab
DOMPurify.addHook('afterSanitizeAttributes', (node) => {
  if (node.tagName === 'A') {
    node.setAttribute('target', '_blank')
    node.setAttribute('rel', 'noopener noreferrer')
  }
})

/** One box per line of text in the range, relative to `origin` (text nodes only, so a
 * selection across paragraphs never draws a box around a whole paragraph). */
function lineBoxes(range: Range, origin: DOMRect): Box[] {
  const boxes: Box[] = []
  const root = range.commonAncestorContainer
  const walker = document.createTreeWalker(
    root.nodeType === Node.TEXT_NODE ? root.parentNode! : root,
    NodeFilter.SHOW_TEXT,
  )
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    if (!range.intersectsNode(node) || !node.textContent?.trim()) continue
    const part = document.createRange()
    part.selectNodeContents(node)
    if (node === range.startContainer) part.setStart(node, range.startOffset)
    if (node === range.endContainer) part.setEnd(node, range.endOffset)
    for (const r of Array.from(part.getClientRects())) {
      if (r.width < 1) continue
      const box = { left: r.left - origin.left, top: r.top - origin.top, width: r.width, height: r.height }
      const sameLine = boxes.find((b) => Math.abs(b.top - box.top) < 4)
      if (sameLine) {
        const right = Math.max(sameLine.left + sameLine.width, box.left + box.width)
        sameLine.left = Math.min(sameLine.left, box.left)
        sameLine.width = right - sameLine.left
      } else boxes.push(box)
    }
  }
  return boxes
}

let nextId = 1

/**
 * Read the draft like a printed page. Select text, pick what kind of change it needs, and it is
 * circled in that colour. Send all marks at once, ask for a change to the whole piece, or approve.
 */
export function ReviewStep({ html, score, issues, belowBar, notice, onAnswer }: Props) {
  const safeHtml = useMemo(() => ({ __html: DOMPurify.sanitize(html) }), [html])
  const wrapper = useRef<HTMLDivElement>(null)
  const article = useRef<HTMLElement>(null)

  const [marks, setMarks] = useState<Mark[]>([])
  const [boxes, setBoxes] = useState<Record<number, Box[]>>({})
  const [pending, setPending] = useState<{ text: string; range: Range; top: number; left: number } | null>(null)
  const [type, setType] = useState<MarkType>('rewrite')
  const [note, setNote] = useState('')
  const [hovered, setHovered] = useState<number | null>(null)
  const [wholePiece, setWholePiece] = useState('')
  const [busy, setBusy] = useState(false)

  // where to draw each mark's circles; again whenever the page reflows
  const measure = useCallback(() => {
    if (!wrapper.current) return
    const origin = wrapper.current.getBoundingClientRect()
    setBoxes(Object.fromEntries(marks.map((m) => [m.id, lineBoxes(m.range, origin)])))
  }, [marks])
  useLayoutEffect(measure, [measure])
  useEffect(() => {
    if (!wrapper.current) return
    const observer = new ResizeObserver(measure)
    observer.observe(wrapper.current)
    return () => observer.disconnect()
  }, [measure])

  function onSelect() {
    const selection = window.getSelection()
    const text = selection?.toString().trim() ?? ''
    if (!selection || selection.isCollapsed || !text || !article.current || !wrapper.current) return
    const range = selection.getRangeAt(0)
    if (!article.current.contains(range.commonAncestorContainer)) return
    const box = range.getBoundingClientRect()
    const origin = wrapper.current.getBoundingClientRect()
    const left = Math.min(Math.max(0, box.left - origin.left), origin.width - 320)
    setPending({ text, range: range.cloneRange(), top: box.bottom - origin.top + 10, left: Math.max(0, left) })
    setNote('')
  }

  function addMark(e?: FormEvent) {
    e?.preventDefault()
    if (!pending) return
    setMarks((all) => [...all, { id: nextId++, type, text: pending.text, note: note.trim(), range: pending.range }])
    setPending(null)
    setNote('')
    window.getSelection()?.removeAllRanges()
  }

  async function send(answer: unknown) {
    setBusy(true)
    await onAnswer(answer).finally(() => setBusy(false))
  }

  function sendMarks() {
    const comments = marks.map((m) => ({
      selected_text: m.text,
      comment: m.note ? `${MARKS[m.type].ask} ${m.note}` : MARKS[m.type].ask,
    }))
    send({ action: 'comments', comments })
  }

  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
      {/* the draft */}
      <div className="min-w-0 space-y-6">
        <div className="space-y-3">
          <Eyebrow>Draft · editor score {Math.round(score * 100)} / 100</Eyebrow>
          {(belowBar || issues.length > 0) && (
            <Notice tone={belowBar ? 'warn' : 'plain'}>
              <p className="font-medium">{belowBar ? 'Below the quality bar. The editor noted:' : 'The editor noted:'}</p>
              <ul className="list-disc space-y-0.5 pl-5 text-muted">
                {issues.map((issue) => (
                  <li key={issue}>{issue}</li>
                ))}
              </ul>
            </Notice>
          )}
          {notice && <Notice>{notice}</Notice>}
        </div>

        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm text-muted">
          <span>Select text to mark it:</span>
          {(Object.keys(MARKS) as MarkType[]).map((t) => (
            <span key={t} className="inline-flex items-center gap-2">
              <span className="h-3 w-3 rounded-full border-2" style={{ borderColor: MARKS[t].color }} />
              {MARKS[t].label}
            </span>
          ))}
        </div>

        <div ref={wrapper} className="relative rounded-xl border border-line bg-surface px-6 py-10 sm:px-12">
          <article
            ref={article}
            onMouseUp={onSelect}
            onKeyUp={onSelect}
            dangerouslySetInnerHTML={safeHtml}
            className="prose prose-lg prose-stone mx-auto max-w-[38rem] font-serif prose-headings:font-serif prose-headings:tracking-tight prose-a:text-accent [&_.image-placeholder]:my-8 [&_.image-placeholder]:rounded-lg [&_.image-placeholder]:border [&_.image-placeholder]:border-dashed [&_.image-placeholder]:border-line-strong [&_.image-placeholder]:p-6 [&_.image-placeholder]:text-center [&_.image-placeholder]:font-sans [&_.image-placeholder]:text-sm [&_.image-placeholder]:text-faint"
          />

          {/* circles around marked text */}
          <div aria-hidden="true" className="pointer-events-none absolute inset-0">
            {marks.map((m, i) =>
              (boxes[m.id] ?? []).map((b, j) => (
                <span
                  key={`${m.id}-${j}`}
                  className="absolute rounded-full border-2 transition-[background-color]"
                  style={{
                    left: b.left - 3,
                    top: b.top - 2,
                    width: b.width + 6,
                    height: b.height + 4,
                    borderColor: MARKS[m.type].color,
                    backgroundColor:
                      hovered === m.id ? `color-mix(in srgb, ${MARKS[m.type].color} 12%, transparent)` : undefined,
                  }}
                >
                  {j === 0 && (
                    <span
                      className="absolute -left-2.5 -top-2.5 flex h-5 w-5 items-center justify-center rounded-full font-sans text-[10px] font-semibold text-white"
                      style={{ backgroundColor: MARKS[m.type].color }}
                    >
                      {i + 1}
                    </span>
                  )}
                </span>
              )),
            )}
          </div>

          {/* the mark picker, under the selected text */}
          {pending && marks.length < MAX_MARKS && (
            <form
              onSubmit={addMark}
              onMouseUp={(e) => e.stopPropagation()}
              style={{ top: pending.top, left: pending.left }}
              className="absolute z-20 w-80 space-y-3 rounded-xl border border-line-strong bg-white p-4 font-sans shadow-2xl"
            >
              <div className="flex items-start gap-2">
                <p className="line-clamp-2 flex-1 font-serif text-sm italic text-muted">“{pending.text}”</p>
                <button
                  type="button"
                  onClick={() => setPending(null)}
                  aria-label="Cancel"
                  className="rounded p-1 text-faint hover:bg-line/60 hover:text-ink"
                >
                  <XIcon />
                </button>
              </div>
              <div className="grid grid-cols-2 gap-1.5" role="radiogroup" aria-label="Kind of change">
                {(Object.keys(MARKS) as MarkType[]).map((t) => (
                  <button
                    type="button"
                    key={t}
                    role="radio"
                    aria-checked={type === t}
                    onClick={() => setType(t)}
                    className={`flex h-9 items-center gap-2 rounded-md border px-2.5 text-sm transition-colors ${
                      type === t ? 'bg-paper font-medium' : 'border-line hover:bg-paper'
                    }`}
                    style={type === t ? { borderColor: MARKS[t].color } : undefined}
                  >
                    <span className="h-3 w-3 shrink-0 rounded-full border-2" style={{ borderColor: MARKS[t].color }} />
                    {MARKS[t].label}
                  </button>
                ))}
              </div>
              <input
                autoFocus
                value={note}
                onChange={(e) => setNote(e.target.value)}
                onKeyDown={(e) => e.key === 'Escape' && setPending(null)}
                placeholder="Add a note (optional)"
                maxLength={500}
                className={inputClass}
              />
              <Button className="w-full">Circle as {MARKS[type].label.toLowerCase()}</Button>
            </form>
          )}
        </div>
      </div>

      {/* notes and decisions */}
      <aside className="space-y-6 lg:sticky lg:top-24 lg:self-start">
        <div className="space-y-3">
          <h3 className="font-serif text-xl font-semibold">
            Your marks <span className="font-sans text-sm font-normal text-faint">{marks.length}</span>
          </h3>
          {marks.length === 0 && (
            <p className="text-sm text-muted">Select any passage in the draft, choose what it needs, and it is circled here.</p>
          )}
          <ol className="space-y-2">
            {marks.map((m, i) => (
              <li
                key={m.id}
                onMouseEnter={() => setHovered(m.id)}
                onMouseLeave={() => setHovered(null)}
                className="group space-y-1 rounded-lg border border-line bg-surface p-3"
              >
                <div className="flex items-center gap-2">
                  <span
                    className="flex h-5 w-5 items-center justify-center rounded-full text-[10px] font-semibold text-white"
                    style={{ backgroundColor: MARKS[m.type].color }}
                  >
                    {i + 1}
                  </span>
                  <span className="flex-1 text-xs font-semibold" style={{ color: MARKS[m.type].color }}>
                    {MARKS[m.type].label}
                  </span>
                  <button
                    type="button"
                    onClick={() => setMarks((all) => all.filter((x) => x.id !== m.id))}
                    aria-label={`Delete mark ${i + 1}`}
                    className="rounded p-1 text-faint opacity-0 hover:bg-line/60 hover:text-ink focus:opacity-100 group-hover:opacity-100"
                  >
                    <XIcon className="h-3 w-3" />
                  </button>
                </div>
                <p className="line-clamp-2 font-serif text-sm italic text-muted">“{m.text}”</p>
                {m.note && <p className="text-sm">{m.note}</p>}
              </li>
            ))}
          </ol>
          {marks.length > 0 && (
            <Button className="w-full" disabled={busy} onClick={sendMarks}>
              {busy ? 'Sending…' : `Apply ${marks.length} mark${marks.length > 1 ? 's' : ''}`}
            </Button>
          )}
        </div>

        <div className="space-y-2 border-t border-line pt-6">
          <label htmlFor="whole-piece" className="text-sm font-medium">
            Change the whole piece
          </label>
          <textarea
            id="whole-piece"
            rows={3}
            value={wholePiece}
            onChange={(e) => setWholePiece(e.target.value)}
            placeholder="e.g. Warmer tone, and a shorter introduction"
            className={inputClass}
          />
          <Button
            variant="secondary"
            className="w-full"
            disabled={busy || !wholePiece.trim()}
            onClick={() => send({ action: 'edit_prompt', comment: wholePiece.trim() })}
          >
            Rewrite the draft
          </Button>
        </div>

        <div className="space-y-2 border-t border-line pt-6">
          <Button
            variant={marks.length ? 'secondary' : 'primary'}
            className="w-full"
            disabled={busy}
            onClick={() => send({ action: 'approve' })}
          >
            {marks.length ? 'Approve without these marks' : 'Approve draft'}
          </Button>
          <p className="text-center text-xs text-faint">Next you choose the title and where to publish.</p>
        </div>
      </aside>
    </div>
  )
}