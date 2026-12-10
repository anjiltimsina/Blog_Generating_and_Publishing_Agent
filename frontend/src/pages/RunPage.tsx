import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getRun, resumeRun, retryRun, type RunDetail } from '../lib/api'
import { StatusBadge } from '../components/StatusBadge'
import { Button, Card, ErrorText } from '../components/ui'
import { FinishedStep } from '../components/steps/FinishedStep'
import { OutputStep } from '../components/steps/OutputStep'
import { ReviewStep } from '../components/steps/ReviewStep'
import { SubTopicsStep } from '../components/steps/SubTopicsStep'

const POLL_MS = 4000

export function RunPage() {
  const { runId = '' } = useParams()
  const [run, setRun] = useState<RunDetail | null>(null)
  const [error, setError] = useState('')

  const load = useCallback(
    () =>
      getRun(runId)
        .then((r) => {
          setRun(r)
          setError('')
        })
        .catch((e) => setError(e.message)),
    [runId],
  )

  // check again every few seconds while the server is working
  useEffect(() => {
    load()
  }, [load])
  useEffect(() => {
    if (run?.status !== 'running') return
    const timer = setInterval(load, POLL_MS)
    return () => clearInterval(timer)
  }, [run?.status, load])

  async function answer(value: unknown) {
    try {
      await resumeRun(runId, value)
      setRun((r) => (r ? { ...r, status: 'running', pause: null } : r))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not send your answer')
    }
  }

  async function retry() {
    try {
      await retryRun(runId)
      setRun((r) => (r ? { ...r, status: 'running', error: null } : r))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Retry failed')
    }
  }

  if (!run) return error ? <ErrorText>{error}</ErrorText> : <p className="text-slate-500">Loading…</p>

  const pause = run.pause
  return (
    <div className="space-y-6">
      <div>
        <Link to="/" className="text-sm text-slate-500 hover:underline">
          ← My blogs
        </Link>
        <div className="mt-2 flex items-center gap-3">
          <h1 className="text-2xl font-semibold">{run.topic}</h1>
          <StatusBadge status={run.status} />
        </div>
      </div>

      <ErrorText>{error}</ErrorText>

      {run.warnings.length > 0 && (
        <details className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
          <summary className="cursor-pointer">{run.warnings.length} note(s) from the writer</summary>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {run.warnings.map((w, i) => (
              <li key={i}>{w}</li>
            ))}
          </ul>
        </details>
      )}

      {run.status === 'running' && (
        <Card>
          <p className="animate-pulse text-slate-600">
            Working on it… research and writing can take a few minutes. This page updates by itself.
          </p>
        </Card>
      )}

      {run.status === 'failed' && (
        <Card title="Something went wrong">
          <ErrorText>{run.error ?? 'The run failed.'}</ErrorText>
          <Button onClick={retry}>Retry from where it stopped</Button>
        </Card>
      )}

      {pause?.type === 'approve_sub_topics' && (
        <SubTopicsStep key={runId + pause.type} subTopics={pause.sub_topics} onAnswer={answer} />
      )}
      {pause?.type === 'review_blog' && (
        <ReviewStep
          key={pause.markdown.length + pause.notice}
          markdown={pause.markdown}
          html={pause.html}
          score={pause.evaluator_score}
          issues={pause.evaluator_issues}
          belowBar={pause.below_quality_bar}
          notice={pause.notice}
          onAnswer={answer}
        />
      )}
      {pause?.type === 'choose_output' && (
        <OutputStep
          title={pause.title}
          description={pause.description}
          platforms={pause.available_platforms}
          onAnswer={answer}
        />
      )}

      {run.status === 'completed' && (
        <FinishedStep runId={runId} downloads={run.downloads} publications={run.publications} />
      )}
    </div>
  )
}