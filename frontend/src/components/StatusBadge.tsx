import type { RunStatus } from '../lib/api'

const LOOK: Record<RunStatus, { dot: string; label: string }> = {
  running: { dot: 'bg-sky-500 animate-pulse', label: 'Working' },
  waiting_for_approval: { dot: 'bg-amber-500', label: 'Needs you' },
  completed: { dot: 'bg-accent', label: 'Done' },
  failed: { dot: 'bg-mark-remove', label: 'Failed' },
  aborted: { dot: 'bg-faint', label: 'Stopped' },
}

export function StatusBadge({ status }: { status: RunStatus }) {
  const look = LOOK[status] ?? LOOK.aborted
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap text-xs font-medium text-muted">
      <span className={`h-1.5 w-1.5 rounded-full ${look.dot}`} />
      {look.label}
    </span>
  )
}