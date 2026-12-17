// Token usage of one blog: totals, estimated cost, and a bar per stage.
import type { RunUsage } from '../lib/api'
import { PROVIDER_NAMES, STAGE_NAMES, cost, tokens } from '../lib/usage'

export function UsagePanel({ usage, running }: { usage: RunUsage | null | undefined; running: boolean }) {
  if (!usage) {
    return (
      <section className="rounded-lg border border-line bg-surface px-5 py-4 text-sm">
        <h2 className="font-serif text-xl font-semibold">Usage</h2>
        <p className="mt-1 text-muted">
          {running ? 'Token counts appear here once the agent makes its first model call.' : 'Usage not recorded for this blog.'}
        </p>
      </section>
    )
  }

  const provider = PROVIDER_NAMES[usage.provider] ?? usage.provider
  const largest = Math.max(...usage.stages.map((s) => s.input_tokens + s.output_tokens), 1)

  return (
    <section className="rounded-lg border border-line bg-surface px-5 py-5 text-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-serif text-xl font-semibold">Usage{running && <span className="ml-2 text-sm font-normal text-faint">so far</span>}</h2>
        <p className="text-muted">
          {provider} · <span className="font-mono text-[13px]">{usage.model}</span>
        </p>
      </div>

      <dl className="mt-4 grid grid-cols-3 gap-4 border-y border-line py-4">
        <Stat label="Total tokens" value={usage.total_tokens.toLocaleString()} />
                <Stat
          label={usage.cost_partial ? 'Estimated cost, without pictures' : 'Estimated cost'}
          value={usage.cost_usd == null ? 'Price unknown' : cost(usage.cost_usd)}
        />
        <Stat label="Model calls" value={String(usage.calls)} />
      </dl>

      <table className="mt-4 w-full">
        <thead>
          <tr className="text-left text-xs uppercase tracking-[0.08em] text-faint">
            <th className="pb-2 font-medium">Stage</th>
            <th className="pb-2 font-medium" />
            <th className="pb-2 text-right font-medium">In / out</th>
          </tr>
        </thead>
        <tbody>
          {usage.stages.map((s) => {
            const total = s.input_tokens + s.output_tokens
            return (
              <tr key={s.stage}>
                <td className="w-24 py-1.5">{STAGE_NAMES[s.stage] ?? s.stage}</td>
                <td className="py-1.5 pr-4">
                  <div className="h-2 rounded-full bg-line/70">
                    <div className="h-2 rounded-full bg-accent" style={{ width: `${Math.max((total / largest) * 100, 2)}%` }} />
                  </div>
                </td>
                <td className="w-32 py-1.5 text-right tabular-nums text-muted">
                  {tokens(s.input_tokens)} / {tokens(s.output_tokens)}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>

      {usage.images && (
        <div className="mt-3 flex flex-wrap items-baseline gap-x-4 gap-y-1 border-t border-line pt-3">
          <span className="w-24">Images</span>
          <span className="min-w-0 flex-1 text-muted">
            {usage.images.count} picture{usage.images.count === 1 ? '' : 's'} ·{' '}
            {PROVIDER_NAMES[usage.images.provider] ?? usage.images.provider} ·{' '}
            <span className="font-mono text-[13px]">{usage.images.model}</span>
          </span>
          <span className="tabular-nums text-muted">
            {usage.images.cost_usd == null ? 'price unknown' : `≈ ${cost(usage.images.cost_usd)}`}
          </span>
        </div>
      )}

      <p className="mt-4 text-xs text-faint">
        {usage.images
          ? `Text billed to your own ${provider} key, pictures to your own ${PROVIDER_NAMES[usage.images.provider] ?? usage.images.provider} key.`
          : `Billed to your own ${provider} key.`}{' '}
        Web searches are covered by Blog Agent.
        {usage.cost_usd != null && ' Cost is an estimate from public prices.'}
      </p>
    </section>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-faint">{label}</dt>
      <dd className="mt-1 font-serif text-2xl tabular-nums">{value}</dd>
    </div>
  )
}