import type { RunStatus } from '../lib/api'

const STYLES: Record<RunStatus, string> = {
  running: 'bg-blue-100 text-blue-800',
  waiting_for_approval: 'bg-amber-100 text-amber-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
  aborted: 'bg-slate-200 text-slate-700',
}

const LABELS: Record<RunStatus, string> = {
  running: 'Working',
  waiting_for_approval: 'Needs you',
  completed: 'Done',
  failed: 'Failed',
  aborted: 'Aborted',
}

export function StatusBadge({ status }: { status: RunStatus }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${STYLES[status] ?? STYLES.aborted}`}>
      {LABELS[status] ?? status}
    </span>
  )
}