import { useState } from 'react'
import { downloadFile, type Publication } from '../../lib/api'
import { Button, Card, ErrorText } from '../ui'

type Props = { runId: string; downloads: string[]; publications: Publication[] }

export function FinishedStep({ runId, downloads, publications }: Props) {
  const [error, setError] = useState('')

  return (
    <Card title="Your blog is ready">
      <div className="flex gap-2">
        {downloads.map((fmt) => (
          <Button
            key={fmt}
            variant="secondary"
            onClick={() => downloadFile(runId, fmt as 'md' | 'html').catch((e) => setError(e.message))}
          >
            Download .{fmt}
          </Button>
        ))}
      </div>
      <ErrorText>{error}</ErrorText>
      {publications.length > 0 && (
        <ul className="space-y-1 text-sm">
          {publications.map((p, i) => (
            <li key={i}>
              {p.platform} {p.draft ? '(draft)' : '(live)'}:{' '}
              {p.url ? (
                <a href={p.url} target="_blank" rel="noreferrer" className="underline">
                  {p.url}
                </a>
              ) : (
                'published'
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}