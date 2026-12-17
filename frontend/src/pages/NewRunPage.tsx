import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { getAi, getImageAi, startRun, type AiSettings, type ImageSettings } from '../lib/api'
import { KeywordInput } from '../components/KeywordInput'
import { ModelPicker } from '../components/ModelPicker'
import { Button, ErrorText, Eyebrow, Field, inputClass } from '../components/ui'

const DEPTHS = [
  { value: 'low', label: 'Quick', hint: 'Fewer sources, a few minutes' },
  { value: 'medium', label: 'Balanced', hint: 'Recommended' },
  { value: 'high', label: 'Thorough', hint: 'Most sources, slowest' },
]

const IMAGE_AMOUNTS = [
  { value: 'none', label: 'None' },
  { value: 'little', label: 'Few' },
  { value: 'medium', label: 'Some' },
  { value: 'high', label: 'Many' },
]

const lines = (text: string) =>
  text
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)

export function NewRunPage() {
  const navigate = useNavigate()
  const [topic, setTopic] = useState('')
  const [title, setTitle] = useState('')
  const [sections, setSections] = useState(5)
  const [depth, setDepth] = useState('medium')
  const [images, setImages] = useState('medium')
  const [keywords, setKeywords] = useState<string[]>([])
  const [urls, setUrls] = useState('')
  const [pdfs, setPdfs] = useState<File[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [ai, setAi] = useState<AiSettings | null>(null)
  const [image, setImage] = useState<ImageSettings | null>(null)

  useEffect(() => {
    getAi()
      .then(setAi)
      .catch(() => setAi(null))
    getImageAi()
      .then(setImage)
      .catch(() => setImage(null))
  }, [])
  const noKey = ai !== null && !ai.connected
  // pictures need a working image model; without one the blog is text only
  const canDraw = !!image?.connected && !image.problem

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    const form = new FormData()
    form.append('topic', topic.trim())
    if (title.trim()) form.append('title', title.trim())
    form.append('num_sections', String(sections))
    form.append('research_depth', depth)
    form.append('image_density', canDraw ? images : 'none')
    keywords.forEach((k) => form.append('search_keywords', k))
    lines(urls).forEach((u) => form.append('reference_urls', u))
    pdfs.forEach((f) => form.append('pdfs', f))
    try {
      const { run_id } = await startRun(form)
      navigate(`/runs/${run_id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start the run')
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl">
      {noKey && (
        // right here, not on another page, so nothing typed below is lost
        <div className="mb-10 space-y-4 rounded-lg border border-amber-200 bg-amber-50/60 p-5">
          <div>
            <p className="font-medium">Add your AI key to create this blog</p>
            <p className="text-sm text-muted">Right here: what you’ve typed below stays as it is.</p>
          </div>
          <ModelPicker
            kind="writing"
            current={null}
            compact
            saveLabel="Test and save key"
            onSaved={setAi}
            actions={<span className="text-xs text-faint">An image model and more options are on Accounts.</span>}
          />
        </div>
      )}

      <form onSubmit={submit}>
        {ai?.connected && (
          <p className="mb-6 text-xs text-faint">
            Writing with {ai.provider_name} · <span className="font-mono">{ai.model}</span>{' '}
            <Link to="/accounts" className="underline">
              change
            </Link>
          </p>
        )}
        <Eyebrow>New blog</Eyebrow>
        <textarea
          required
          minLength={3}
          maxLength={500}
          rows={1}
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="What should the blog be about?"
          aria-label="Topic"
          className="field-sizing-content mt-2 w-full resize-none border-0 bg-transparent p-0 font-serif text-4xl font-semibold leading-tight tracking-tight placeholder:text-faint/70 focus:outline-none focus:ring-0"
          autoFocus={!noKey}
        />
        <p className="mt-3 text-muted">The agent proposes a plan first and waits for you before researching and writing.</p>

        <div className="mt-8 border-t border-line">
          <Field label="Title" hint="Optional. Leave empty and the agent writes one.">
            <input maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} className={inputClass} />
          </Field>
          <Field label="Sections" hint="How many parts the blog has.">
            <div className="flex items-center gap-4">
              <input
                type="range"
                min={1}
                max={10}
                value={sections}
                onChange={(e) => setSections(Number(e.target.value))}
                className="w-full accent-accent"
                aria-label="Number of sections"
              />
              <span className="w-6 text-right font-serif text-xl">{sections}</span>
            </div>
          </Field>
          <Field label="Research depth">
            <div className="grid gap-2 sm:grid-cols-3">
              {DEPTHS.map((d) => (
                <button
                  type="button"
                  key={d.value}
                  onClick={() => setDepth(d.value)}
                  aria-pressed={depth === d.value}
                  className={`rounded-lg border px-4 py-3 text-left transition-colors ${
                    depth === d.value ? 'border-accent bg-accent-soft' : 'border-line-strong bg-surface hover:bg-paper'
                  }`}
                >
                  <span className="block text-sm font-medium">{d.label}</span>
                  <span className="block text-xs text-muted">{d.hint}</span>
                </button>
              ))}
            </div>
          </Field>
          <Field label="Images" hint={canDraw && image?.connected ? `Drawn by ${image.model}.` : 'Needs an image model.'}>
            <div className={`flex flex-wrap gap-2 ${canDraw ? '' : 'opacity-50'}`}>
              {IMAGE_AMOUNTS.map((a) => {
                const on = (canDraw ? images : 'none') === a.value
                return (
                  <button
                    type="button"
                    key={a.value}
                    disabled={!canDraw}
                    onClick={() => setImages(a.value)}
                    aria-pressed={on}
                    className={`rounded-full border px-4 py-1.5 text-sm transition-colors disabled:cursor-not-allowed ${
                      on ? 'border-accent bg-accent-soft text-accent' : 'border-line-strong bg-surface hover:bg-paper'
                    }`}
                  >
                    {a.label}
                  </button>
                )
              })}
            </div>
            {!canDraw && (
              <p className="mt-2 text-xs text-faint">
                This blog will be text only.{' '}
                <Link to="/accounts" className="text-accent underline">
                  Add an image model on Accounts
                </Link>{' '}
                to include pictures.
              </p>
            )}
          </Field>
          <Field label="Search keywords" hint="Optional. Words the research should focus on, for the whole blog.">
            <KeywordInput value={keywords} onChange={setKeywords} placeholder="e.g. Jumla, micro-grid" />
          </Field>
          <Field label="Reference links" hint="Optional. Pages the agent should read, one per line.">
            <textarea
              rows={3}
              value={urls}
              onChange={(e) => setUrls(e.target.value)}
              placeholder="https://"
              className={inputClass}
            />
          </Field>
          <Field label="PDF files" hint="Optional. Reports or notes to draw on.">
            <input
              type="file"
              accept="application/pdf"
              multiple
              onChange={(e) => setPdfs(Array.from(e.target.files ?? []))}
              className="text-sm text-muted file:mr-3 file:h-9 file:rounded-md file:border file:border-line-strong file:bg-surface file:px-3 file:text-sm file:text-ink hover:file:bg-paper"
            />
          </Field>
        </div>

        <div className="mt-8 flex items-center gap-4">
          <Button disabled={busy || noKey || topic.trim().length < 3}>{busy ? 'Starting…' : 'Create plan'}</Button>
          {noKey && <span className="text-xs text-faint">Ready once your key is saved.</span>}
          <ErrorText>{error}</ErrorText>
        </div>
      </form>
    </div>
  )
}