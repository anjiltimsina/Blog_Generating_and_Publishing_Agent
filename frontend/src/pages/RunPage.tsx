import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { deleteRun, getRun, resumeRun, retryRun, type RunDetail } from '../lib/api'
import { StatusBadge } from '../components/StatusBadge'
import { Button, ErrorText, Eyebrow, Notice, Spinner } from '../components/ui'
import { CheckIcon } from '../components/icons'
import { FinishedStep } from '../components/steps/FinishedStep'
import { OutputStep } from '../components/steps/OutputStep'
import { ResearchProgress } from '../components/steps/ResearchProgress'
import { ReviewStep } from '../components/steps/ReviewStep'
import { SubTopicsStep } from '../components/steps/SubTopicsStep'
import { UsagePanel } from '../components/UsagePanel'

const POLL_MS = 3000

const STEPS = ['Plan', 'Research', 'Review', 'Publish'] as const

/** Which step the run is on, from its status, the question it waits on and its progress. */
function currentStep(run: RunDetail, lastPause: string): number {
  if (run.status === 'completed') return 4
  const pause = run.pause?.type ?? lastPause
  if (pause === 'choose_output') return 3
  if (pause === 'review_blog') return 2
  const started = run.progress?.sections.some((s) => s.status !== 'waiting')
  if (pause === 'approve_sub_topics' && !run.pause) return 1
  if (started && !run.downloads.length) return 1
  if (run.downloads.length) return 2
  return 0
}

const WORKING_TEXT: Record<number, string> = {
  0: 'Planning the sections',
  2: 'Applying your changes and re-checking the draft',
  3: 'Publishing',
}

export function RunPage() {
  const { runId = '' } = useParams()
  const [run, setRun] = useState<RunDetail | null>(null)
  const [lastPause, setLastPause] = useState('')
  const [error, setError] = useState('')

  const load = useCallback(
    () =>
      getRun(runId)
        .then((r) => {
          setRun(r)
          if (r.pause) setLastPause(r.pause.type)
          setError('')
        })
        .catch((e) => setError(e.message)),
    [runId],
  )

  // check again every few seconds while the agent is working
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
      window.scrollTo({ top: 0, behavior: 'smooth' })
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

  if (!run) return error ? <ErrorText>{error}</ErrorText> : <p className="text-muted">Loading…</p>

  const step = currentStep(run, lastPause)
  const pause = run.pause
  const researching = run.status === 'running' && step === 1 && !!run.progress?.sections.length

  return (
    <div className="space-y-10">
      <header className="space-y-6 border-b border-line pb-8">
        <Link to="/" className="text-sm text-muted hover:text-ink">
          My blogs
        </Link>
        <div className="space-y-3">
          <div className="flex items-center gap-4">
            <Eyebrow>Blog</Eyebrow>
            <StatusBadge status={run.status} />
          </div>
          <h1 className="max-w-4xl font-serif text-4xl font-semibold leading-tight tracking-tight">{run.topic}</h1>
        </div>
        <ol className="flex flex-wrap items-center gap-x-3 gap-y-2 text-sm" aria-label="Progress">
          {STEPS.map((label, i) => {
            const done = i < step
            const current = i === step
            return (
              <li key={label} className="flex items-center gap-3" aria-current={current ? 'step' : undefined}>
                <span
                  className={`flex h-6 w-6 items-center justify-center rounded-full border text-xs ${
                    done
                      ? 'border-accent bg-accent text-white'
                      : current
                        ? 'border-accent text-accent'
                        : 'border-line-strong text-faint'
                  }`}
                >
                  {done ? <CheckIcon className="h-3 w-3" /> : i + 1}
                </span>
                <span className={current ? 'font-medium text-ink' : done ? 'text-ink' : 'text-faint'}>{label}</span>
                {i < STEPS.length - 1 && <span className="h-px w-10 bg-line-strong" />}
              </li>
            )
          })}
        </ol>
      </header>

      <ErrorText>{error}</ErrorText>

        

      {researching && <ResearchProgress sections={run.progress!.sections} writing={run.progress!.writing} />}

      {run.status === 'running' && !researching && (
        <Notice>
          <p className="flex items-center gap-3 font-medium">
            <Spinner /> {WORKING_TEXT[step] ?? 'Working'}
          </p>
          <p className="pl-7 text-muted">This page updates by itself.</p>
        </Notice>
      )}

      {run.status === 'failed' && (
        <Notice tone="error">
          <p className="font-medium">The run stopped</p>
          <p className="text-muted">{run.error ?? 'Something went wrong.'}</p>
          {run.error?.includes('Accounts page') && (
            <Link to="/accounts" className="inline-block font-medium text-accent underline">
              Go to Accounts
            </Link>
          )}
          <Button className="mt-3" onClick={retry}>
            Continue from where it stopped
          </Button>
        </Notice>
      )}

      {pause?.type === 'approve_sub_topics' && (
        <SubTopicsStep key={runId + pause.type} subTopics={pause.sub_topics} onAnswer={answer} />
      )}
      {pause?.type === 'review_blog' && (
        <ReviewStep
          key={pause.markdown}
          html={pause.html}
          score={pause.evaluator_score}
          issues={pause.evaluator_issues}
          belowBar={pause.below_quality_bar}
          notice={pause.notice}
          onAnswer={answer}
        />
      )}
      {pause?.type === 'choose_output' && (
        <OutputStep title={pause.title} description={pause.description} platforms={pause.available_platforms} onAnswer={answer} />
      )}

            {run.status === 'completed' && (
        <FinishedStep
          runId={runId}
          downloads={run.downloads}
          publications={run.publications}
          problems={run.warnings.filter((w) => w.startsWith('Publishing to') || w.startsWith("Platform '"))}
          onPublished={load}
        />
      )}
      <UsagePanel usage={run.usage} running={run.status === 'running' || run.status === 'waiting_for_approval'} />
      {/* delete: at the bottom, with an inline confirmation */}
      <DeleteBlog runId={runId} running={run.status === 'running'} />
    </div>
  )
}

function DeleteBlog({ runId, running }: { runId: string; running: boolean }) {
  const navigate = useNavigate()
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function remove() {
    setBusy(true)
    setError('')
    try {
      await deleteRun(runId)
      navigate('/', { replace: true })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete the blog')
      setBusy(false)
    }
  }

  return (
    <section className="flex flex-wrap items-center gap-3 border-t border-line pt-6 text-sm">
      {!confirming ? (
        <>
          <Button variant="danger" disabled={running} onClick={() => setConfirming(true)}>
            Delete blog
          </Button>
          {running && <span className="text-faint">You can delete it once the agent has stopped.</span>}
        </>
      ) : (
        <>
          <span className="font-medium">Delete this blog? This can’t be undone.</span>
          <span className="text-faint">Posts already on dev.to or WordPress stay there.</span>
          <div className="flex w-full gap-2 sm:ml-auto sm:w-auto">
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button variant="destructive" disabled={busy} onClick={remove}>
              {busy ? 'Deleting…' : 'Delete'}
            </Button>
          </div>
        </>
      )}
      {error && <ErrorText>{error}</ErrorText>}
    </section>
  )
}