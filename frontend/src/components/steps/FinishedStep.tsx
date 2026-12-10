import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { downloadFile, getRunMarkdown, listIntegrations, publishRun, type Integration, type Publication } from '../../lib/api'

import { PLATFORMS } from '../../lib/platforms'
import { ArrowIcon, DownloadIcon } from '../icons'
import { Button, ErrorText, Section } from '../ui'

type Props = {
  runId: string
  downloads: string[]
  publications: Publication[]
  problems: string[]
  onPublished: () => void
}

/** dev.to drafts have no public page (their link is a 404), so send people to the dashboard instead. */
function publicationLink(p: Publication): { href: string; label: string } | null {
  if (p.platform === 'devto' && p.draft) return { href: 'https://dev.to/dashboard', label: 'Open dev.to dashboard' }
  if (p.platform === 'wordpress' && p.draft) return { href: p.url ?? '', label: 'Open draft' }
  return p.url ? { href: p.url, label: 'Open' } : null
}

export function FinishedStep({ runId, downloads, publications, problems, onPublished }: Props) {
  const [error, setError] = useState('')
  const [integrations, setIntegrations] = useState<Integration[]>([])
  const connected = integrations.map((i) => i.platform)
  const accountFor = (platform: string) => integrations.find((i) => i.platform === platform)?.account


  const [busy, setBusy] = useState('')
  const [markdown, setMarkdown] = useState<string | null>(null)
  const [readError, setReadError] = useState('')

  useEffect(() => {
    listIntegrations()
      .then(setIntegrations)
      .catch(() => setIntegrations([]))
  }, [])

  useEffect(() => {
    getRunMarkdown(runId)
      .then(setMarkdown)
      .catch((e) => setReadError(e instanceof Error ? e.message : 'Could not load the blog'))
  }, [runId])

  // the blog is model-written: render the Markdown, then strip anything active
  const html = useMemo(
    () => (markdown === null ? null : { __html: DOMPurify.sanitize(marked.parse(markdown, { async: false }) as string) }),
    [markdown],
  )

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
    <div className="space-y-12">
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
            {publications.map((p, i) => {
              const link = publicationLink(p)
              return (
                <li key={i} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3 text-sm">
                  <span className="font-medium">{PLATFORMS[p.platform]?.name ?? p.platform}</span>
                                    <span className="text-muted">
                    {p.draft ? 'Saved as draft' : 'Published'}
                    {accountFor(p.platform) && (
                      <>
                        {' '}
                        in account <span className="font-medium text-ink">{accountFor(p.platform)}</span>
                      </>
                    )}
                  </span>
                  {p.platform === 'devto' && p.draft && (
                    <span className="w-full text-xs text-faint">
                      To see it, log in to dev.to as this account, then open your dashboard.
                    </span>
                  )}                  
                  {link?.href && (
                    <a
                      href={link.href}
                      target="_blank"
                      rel="noreferrer"
                      className="ml-auto inline-flex items-center gap-1 font-medium text-accent hover:underline"
                    >
                      {link.label} <ArrowIcon />
                    </a>
                  )}
                </li>
              )
            })}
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
        {problems.map((p) => (
          <ErrorText key={p}>{p}</ErrorText>
        ))}
        <ErrorText>{error}</ErrorText>
      </Section>

      <Section title="Read the blog">
        {readError && <ErrorText>{readError}</ErrorText>}
        {!html && !readError && <p className="text-muted">Loading…</p>}
        {html && (
          <div className="rounded-xl border border-line bg-surface px-6 py-10 sm:px-12">
            <article
              dangerouslySetInnerHTML={html}
              className="prose prose-lg prose-stone mx-auto max-w-[40rem] font-serif prose-headings:font-serif prose-headings:tracking-tight prose-a:text-accent [&_.image-placeholder]:my-8 [&_.image-placeholder]:rounded-lg [&_.image-placeholder]:border [&_.image-placeholder]:border-dashed [&_.image-placeholder]:border-line-strong [&_.image-placeholder]:p-6 [&_.image-placeholder]:text-center [&_.image-placeholder]:font-sans [&_.image-placeholder]:text-sm [&_.image-placeholder]:text-faint"
            />
          </div>
        )}
      </Section>
    </div>
  )
}