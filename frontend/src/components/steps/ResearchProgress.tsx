import type { SectionProgress } from '../../lib/api'
import { CheckIcon, SearchIcon, XIcon } from '../icons'
import { Notice, Section, Spinner } from '../ui'

const MAX_ATTEMPTS = 3

const STATUS_TEXT: Record<SectionProgress['status'], string> = {
  waiting: 'Waiting to start',
  searching: 'Searching the web',
  reading: 'Reading sources',
  checking: 'Checking the notes',
  done: 'Done',
  failed: 'Could not research this section',
}

/** One card per section, updated live while the agent researches. */
export function ResearchProgress({ sections, writing }: { sections: SectionProgress[]; writing: boolean }) {
  const finished = sections.filter((s) => s.status === 'done' || s.status === 'failed').length
  const percent = sections.length ? Math.round((finished / sections.length) * 100) : 0

  return (
    <Section
      title="Research"
      aside={
        <span className="text-sm text-muted">
          {finished} of {sections.length} sections
        </span>
      }
    >
      <div className="h-1 overflow-hidden rounded-full bg-line">
        <div className="h-full rounded-full bg-accent transition-all duration-700" style={{ width: `${percent}%` }} />
      </div>

      {writing && (
        <Notice tone="success">
          <p className="flex items-center gap-3 font-medium">
            <Spinner /> Writing the draft from the research
          </p>
          <p className="pl-7 text-muted">This usually takes under a minute.</p>
        </Notice>
      )}

      <div className="grid gap-3 md:grid-cols-2">
        {sections.map((s) => (
          <SectionCard key={s.id} section={s} />
        ))}
      </div>
    </Section>
  )
}

function SectionCard({ section: s }: { section: SectionProgress }) {
  const active = s.status === 'searching' || s.status === 'reading' || s.status === 'checking'
  const retrying = active && s.attempt > 1
  return (
    <article
      className={`space-y-3 rounded-lg border bg-surface p-5 transition-colors ${
        active ? 'border-accent/40' : 'border-line'
      }`}
    >
      <div className="flex items-start gap-3">
        <h3 className="min-w-0 flex-1 font-serif text-lg font-semibold leading-snug">{s.title}</h3>
        <StatusIcon status={s.status} />
      </div>

      <p className={`text-sm ${s.status === 'failed' ? 'text-mark-remove' : 'text-muted'}`}>
        {STATUS_TEXT[s.status]}
        {retrying && ` · attempt ${s.attempt} of ${MAX_ATTEMPTS}`}
      </p>

      {s.query && s.status !== 'done' && (
        <p className="flex items-start gap-2 font-serif text-[15px] italic text-ink/80">
          <SearchIcon className="mt-1 h-3.5 w-3.5 shrink-0 not-italic text-faint" />
          {s.query}
        </p>
      )}

      {(s.sources !== null || s.score !== null) && (
        <dl className="flex gap-6 border-t border-line pt-3 text-xs text-muted">
          {s.sources !== null && (
            <div>
              <dt className="text-faint">Sources</dt>
              <dd className="mt-0.5 text-sm text-ink">{s.sources}</dd>
            </div>
          )}
          {s.score !== null && (
            <div>
              <dt className="text-faint">Quality</dt>
              <dd className={`mt-0.5 text-sm ${s.score >= 0.7 ? 'text-accent' : 'text-amber-700'}`}>
                {Math.round(s.score * 100)} / 100
              </dd>
            </div>
          )}
        </dl>
      )}
    </article>
  )
}

function StatusIcon({ status }: { status: SectionProgress['status'] }) {
  if (status === 'done')
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-accent text-white">
        <CheckIcon />
      </span>
    )
  if (status === 'failed')
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-rose-100 text-mark-remove">
        <XIcon className="h-3 w-3" />
      </span>
    )
  if (status === 'waiting') return <span className="mt-1.5 h-3 w-3 rounded-full border-2 border-line-strong" />
  return <Spinner className="mt-1 h-4 w-4" />
}