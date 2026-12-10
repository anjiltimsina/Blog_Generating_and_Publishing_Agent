import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { downloadFile, listIntegrations, publishRun, type Publication } from '../../lib/api'
import { PLATFORMS } from '../../lib/platforms'
import { ArrowIcon, DownloadIcon } from '../icons'
import { Button, ErrorText, Section } from '../ui'

type Props = { runId: string; downloads: string[]; publications: Publication[]; onPublished: () => void }

export function FinishedStep({ runId, downloads, publications, onPublished }: Props) {
  const [error, setError] = useState('')
  const [connected, setConnected] = useState<string[]>([])
  const [busy, setBusy] = useState('')

  useEffect(() => {
    listIntegrations()
      .then((items) => setConnected(items.map((i) => i.platform)))
      .catch(() => setConnected([]))
  }, [])

  async function publish(platform: string) {
    setError('')
    setBusy(platform)
    try {
      const out = await publishRun(runId, [platform], true)
      if (out.warnings.length) setError(out.warnings.join(' '))
      onPublished()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Publishing failed')
    } finally {
      setBusy('')
    }
  }

  return (
    <Section title="Your blog is ready">
      <div className="flex flex-wrap gap-2">
        {downloads.map((fmt) => (
          <Button
            key={fmt}
            variant="secondary"
            onClick={() => downloadFile(runId, fmt as 'md' | 'html').catch((e) => setError(e.message))}
          >
            <DownloadIcon /> Download {fmt === 'md' ? 'Markdown' : 'HTML'}
          </Button>
        ))}
      </div>

      {publications.length > 0 && (
        <ul className="divide-y divide-line border-y border-line">
          {publications.map((p, i) => (
            <li key={i} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3 text-sm">
              <span className="font-medium">{PLATFORMS[p.platform]?.name ?? p.platform}</span>
              <span className="text-muted">{p.draft ? 'Saved as draft' : 'Published'}</span>
              {p.url && (
                <a
                  href={p.platform === 'devto' && p.draft ? 'https://dev.to/dashboard' : p.url}
                  target="_blank"
                  rel="noreferrer"
                  className="ml-auto inline-flex items-center gap-1 font-medium text-accent hover:underline"
                >
                  {p.platform === 'devto' && p.draft ? 'Open dev.to dashboard' : 'Open'} <ArrowIcon />
                </a>
              )}
            </li>
          ))}
        </ul>
      )}

      <div className="space-y-2 pt-2">
        <p className="text-sm text-muted">Post it as a draft to another account</p>
        {connected.length === 0 ? (
          <Link to="/accounts" className="text-sm font-medium text-accent hover:underline">
            Connect an account
          </Link>
        ) : (
          <div className="flex gap-2">
            {connected.map((p) => (
              <Button key={p} variant="secondary" disabled={!!busy} onClick={() => publish(p)}>
                {busy === p ? 'Posting…' : (PLATFORMS[p]?.name ?? p)}
              </Button>
            ))}
          </div>
        )}
      </div>
      <ErrorText>{error}</ErrorText>
    </Section>
  )
}