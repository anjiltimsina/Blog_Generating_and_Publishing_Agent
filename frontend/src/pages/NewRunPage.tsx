import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { startRun } from '../lib/api'
import { Button, Card, ErrorText, inputClass } from '../components/ui'

/** "a, b , c" -> ["a", "b", "c"]; also accepts one per line. */
const splitList = (text: string) =>
  text
    .split(/[\n,]/)
    .map((s) => s.trim())
    .filter(Boolean)

export function NewRunPage() {
  const navigate = useNavigate()
  const [topic, setTopic] = useState('')
  const [title, setTitle] = useState('')
  const [sections, setSections] = useState(5)
  const [depth, setDepth] = useState('medium')
  const [keywords, setKeywords] = useState('')
  const [urls, setUrls] = useState('')
  const [pdfs, setPdfs] = useState<File[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    const form = new FormData()
    form.append('topic', topic.trim())
    if (title.trim()) form.append('title', title.trim())
    form.append('num_sections', String(sections))
    form.append('research_depth', depth)
    splitList(keywords).forEach((k) => form.append('search_keywords', k))
    splitList(urls).forEach((u) => form.append('reference_urls', u))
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
    <form onSubmit={submit} className="space-y-6">
      <h1 className="text-2xl font-semibold">New blog</h1>
      <Card>
        <label className="block text-sm">
          Topic *
          <input
            required
            minLength={3}
            maxLength={500}
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="How solar energy is changing rural Nepal"
            className={inputClass}
          />
        </label>
        <label className="block text-sm">
          Title (optional, otherwise one is written for you)
          <input maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} className={inputClass} />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-sm">
            Sections: {sections}
            <input
              type="range"
              min={1}
              max={10}
              value={sections}
              onChange={(e) => setSections(Number(e.target.value))}
              className="mt-3 w-full"
            />
          </label>
          <label className="block text-sm">
            Research depth
            <select value={depth} onChange={(e) => setDepth(e.target.value)} className={inputClass}>
              <option value="low">Low (fast, fewer sources)</option>
              <option value="medium">Medium</option>
              <option value="high">High (slow, most sources)</option>
            </select>
          </label>
        </div>
      </Card>

      <Card title="Optional sources">
        <label className="block text-sm">
          Search keywords (comma or one per line, max 10)
          <textarea rows={2} value={keywords} onChange={(e) => setKeywords(e.target.value)} className={inputClass} />
        </label>
        <label className="block text-sm">
          Reference URLs (one per line, max 10)
          <textarea
            rows={3}
            value={urls}
            onChange={(e) => setUrls(e.target.value)}
            placeholder="https://..."
            className={inputClass}
          />
        </label>
        <label className="block text-sm">
          PDF files
          <input
            type="file"
            accept="application/pdf"
            multiple
            onChange={(e) => setPdfs(Array.from(e.target.files ?? []))}
            className="mt-1 block text-sm"
          />
        </label>
      </Card>

      <ErrorText>{error}</ErrorText>
      <Button disabled={busy}>{busy ? 'Starting…' : 'Start writing'}</Button>
    </form>
  )
}