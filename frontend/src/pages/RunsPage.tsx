import { useEffect, useState } from 'react'
import { listRuns, type RunSummary } from '../lib/api'
import { StatusBadge } from '../components/StatusBadge'

export function RunsPage() {
  const [runs, setRuns] = useState<RunSummary[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    listRuns()
      .then(setRuns)
      .catch((err) => setError(err.message))
  }, [])

  return (
    <section>
      <h1 className="mb-4 text-2xl font-semibold">My blogs</h1>
      {error && <p className="text-red-600">{error}</p>}
      {!runs && !error && <p className="text-slate-500">Loading…</p>}
      {runs?.length === 0 && <p className="text-slate-500">No blogs yet.</p>}
      <ul className="divide-y divide-slate-200 rounded-xl bg-white shadow">
        {runs?.map((run) => (
          <li key={run.run_id} className="flex items-center gap-3 px-4 py-3">
            <span className="flex-1 truncate">{run.topic}</span>
            <StatusBadge status={run.status} />
            <span className="w-28 text-right text-xs text-slate-500">
              {new Date(run.created_at).toLocaleDateString()}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}