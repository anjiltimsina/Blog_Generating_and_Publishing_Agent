import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listRuns, type RunSummary } from '../lib/api'
import { StatusBadge } from '../components/StatusBadge'
import { ErrorText, PageTitle } from '../components/ui'
import { approxCost, tokens } from '../lib/usage'

const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'long', year: 'numeric' })

export function RunsPage() {
  const [runs, setRuns] = useState<RunSummary[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    listRuns()
      .then(setRuns)
      .catch((err) => setError(err.message))
  }, [])

  return (
    <>
      <PageTitle
        eyebrow="Your writing"
        title="My blogs"
        actions={
          <Link
            to="/new"
            className="inline-flex h-10 items-center rounded-md bg-accent px-4 text-sm font-medium text-white hover:bg-accent-dark"
          >
            New blog
          </Link>
        }
      />
      <ErrorText>{error}</ErrorText>
      {!runs && !error && <p className="text-muted">Loading…</p>}

      {runs?.length === 0 && (
        <div className="rounded-xl border border-dashed border-line-strong px-8 py-16 text-center">
          <p className="font-serif text-2xl">Nothing written yet</p>
          <p className="mx-auto mt-2 max-w-md text-sm text-muted">
            Give the agent a topic. It plans the sections and waits for your go-ahead before researching.
          </p>
          <Link to="/new" className="mt-6 inline-block text-sm font-medium text-accent hover:underline">
            Start your first blog
          </Link>
        </div>
      )}

      {runs && runs.length > 0 && (
        <>
        <div className="hidden gap-x-6 px-2 pb-2 text-xs uppercase tracking-[0.08em] text-faint sm:flex">
          <span className="flex-1">Blog</span>
          <span>Status</span>
          <span className="w-36 text-right">Tokens</span>
          <span className="w-36 text-right">Date</span>
        </div>
        <ul className="divide-y divide-line border-y border-line">
          {runs.map((run) => (
            <li key={run.run_id}>
              <Link
                to={`/runs/${run.run_id}`}
                className="group flex flex-wrap items-center gap-x-6 gap-y-1 py-5 transition-colors hover:bg-surface sm:px-2"
              >
                <span className="min-w-0 flex-1 font-serif text-xl group-hover:text-accent">{run.topic}</span>
                <StatusBadge status={run.status} />
                <TokensCell run={run} />
                <span className="w-36 text-right text-sm text-faint">{formatDate(run.created_at)}</span>
              </Link>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-faint">
          Cost is an estimate from public prices, shown only for models with a known price. A “+” means some
          pictures have no known price.
                  </p>
        </>
      )}
    </>
  )
}

/** Tokens used so far, with the estimated cost when the model's price is known. */
function TokensCell({ run }: { run: RunSummary }) {
  const u = run.usage
  const working = run.status === 'running' || run.status === 'waiting_for_approval'
  return (
    <span className="w-36 text-right text-sm tabular-nums">
      {!u ? (
        <span className="text-faint">–</span>
      ) : (
        <>
          <span className="text-ink">{tokens(u.total_tokens)}</span>{' '}
          <span className="text-faint">
                        {working ? 'so far' : u.cost_usd == null ? 'price unknown' : approxCost(u.cost_usd, u.cost_partial)}
          </span>
        </>
      )}
    </span>
  )
}