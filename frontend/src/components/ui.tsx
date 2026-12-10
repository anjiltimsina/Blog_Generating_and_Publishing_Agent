// Shared building blocks for the editorial look: paper, ink, one green accent.
import type { ButtonHTMLAttributes, ReactNode } from 'react'

export const inputClass =
  'w-full rounded-md border border-line-strong bg-white px-3 py-2 text-sm text-ink placeholder:text-faint ' +
  'focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/15'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'destructive'
type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: 'sm' | 'md' }

const LOOKS: Record<Variant, string> = {
  primary: 'bg-accent text-white hover:bg-accent-dark',
  secondary: 'border border-line-strong bg-surface text-ink hover:bg-paper',
  ghost: 'text-muted hover:bg-line/50 hover:text-ink',
  danger: 'text-mark-remove hover:bg-rose-50',
  destructive: 'bg-mark-remove text-white hover:bg-rose-900',
}

export function Button({ variant = 'primary', size = 'md', className = '', ...props }: ButtonProps) {
  const pad = size === 'sm' ? 'h-8 px-3 text-xs' : 'h-10 px-4 text-sm'
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-md font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${pad} ${LOOKS[variant]} ${className}`}
    />
  )
}

/** Small uppercase label above a title, like a magazine kicker. */
export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="text-xs font-medium uppercase tracking-[0.08em] text-muted">{children}</p>
}

/** Serif page title with optional kicker, subtitle and actions. */
export function PageTitle(props: { eyebrow?: ReactNode; title: ReactNode; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="mb-10 flex flex-wrap items-end gap-4">
      <div className="min-w-0 flex-1 space-y-2">
        {props.eyebrow && <Eyebrow>{props.eyebrow}</Eyebrow>}
        <h1 className="font-serif text-4xl font-semibold leading-tight tracking-tight">{props.title}</h1>
        {props.subtitle && <p className="max-w-2xl text-muted">{props.subtitle}</p>}
      </div>
      {props.actions}
    </header>
  )
}

/** A block of content with a serif heading. */
export function Section({ title, aside, children }: { title?: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section className="space-y-5">
      {title && (
        <div className="flex items-baseline justify-between gap-4 border-b border-line pb-3">
          <h2 className="font-serif text-2xl font-semibold">{title}</h2>
          {aside}
        </div>
      )}
      {children}
    </section>
  )
}

/** A quiet bordered message box. */
export function Notice({ tone = 'plain', children }: { tone?: 'plain' | 'warn' | 'error' | 'success'; children: ReactNode }) {
  const look = {
    plain: 'border-line bg-surface',
    warn: 'border-amber-200 bg-amber-50/60',
    error: 'border-rose-200 bg-rose-50/60',
    success: 'border-accent/20 bg-accent-soft',
  }[tone]
  return <div className={`space-y-1 rounded-lg border px-4 py-3 text-sm ${look}`}>{children}</div>
}

/** Label on the left, control on the right. */
export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <div className="grid gap-2 border-b border-line py-5 sm:grid-cols-[12rem_1fr] sm:gap-8">
      <div>
        <p className="text-sm font-medium">{label}</p>
        {hint && <p className="mt-0.5 text-xs text-faint">{hint}</p>}
      </div>
      <div className="min-w-0">{children}</div>
    </div>
  )
}

export function ErrorText({ children }: { children: ReactNode }) {
  return children ? <p className="text-sm text-mark-remove">{children}</p> : null
}

export function Spinner({ className = 'h-4 w-4' }: { className?: string }) {
  return <span className={`inline-block animate-spin rounded-full border-2 border-line border-t-accent ${className}`} />
}