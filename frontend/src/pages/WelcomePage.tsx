import { useEffect, useMemo, useRef, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { useAuth } from '../lib/auth'
import { getAi, type AiSettings } from '../lib/api'
import { KeySetup } from '../components/KeySetup'
import { SAMPLES, type Sample } from '../lib/samples'
import { XIcon } from '../components/icons'
import { Button } from '../components/ui'

const TINTS = ['bg-accent-soft text-accent', 'bg-[#f3ead9] text-[#8a5a14]', 'bg-[#e6ebf3] text-mark-cite']

/** After the first sign-in: the sample blogs (step 1), then the AI key (step 2, optional) for
 * anyone without one. With `browse`, the same samples inside the app, from the Samples menu. */
export function WelcomePage({ browse = false }: { browse?: boolean }) {
  const { user, loading, finishWelcome } = useAuth()
  const navigate = useNavigate()
  const track = useRef<HTMLDivElement>(null)
  const [active, setActive] = useState(0)
  const [reading, setReading] = useState<Sample | null>(null)
  const [step, setStep] = useState<'samples' | 'key'>('samples')
  const [ai, setAi] = useState<AiSettings | null>(null)

  useEffect(() => {
    if (!browse && user) getAi().then(setAi).catch(() => setAi(null))
  }, [browse, user])

  // keep the dots in step when the cards are swiped (phone) or scrolled
  useEffect(() => {
    const el = track.current
    if (!el) return
    const onScroll = () => {
      const card = el.firstElementChild as HTMLElement | null
      if (!card) return
      const step = card.offsetWidth + 20
      if (el.scrollWidth > el.clientWidth + 4) setActive(Math.round(el.scrollLeft / step))
    }
    el.addEventListener('scroll', onScroll, { passive: true })
    return () => el.removeEventListener('scroll', onScroll)
  }, [])

  if (loading) return <p className="p-10 text-muted">Loading…</p>
  if (!user) return <Navigate to="/login" replace />
  if (!SAMPLES.length) return <Navigate to="/" replace />

  function go(index: number) {
    const next = Math.max(0, Math.min(SAMPLES.length - 1, index))
    setActive(next)
    const card = track.current?.children[next] as HTMLElement | undefined
    card?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' })
  }

  async function leave(to: string) {
    await finishWelcome()
    navigate(to, { replace: true })
  }

  /** Users without a writing key are offered the key step next. It is optional: they can skip
   * into the site and add the key later on Accounts or on the New blog page. */
  const needsKey = ai !== null && !ai.connected
  const next = () => (needsKey ? setStep('key') : leave('/new'))
  const showSteps = !browse && needsKey

  if (browse) return <div className="-my-12">{samplesView()}</div>

  return (
    <div className="flex min-h-screen flex-col">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-6xl items-center px-6 py-4">
          <span className="font-serif text-xl font-semibold">Blog Agent</span>
          {showSteps && (
            <ol className="ml-auto hidden items-center gap-3 text-sm sm:flex" aria-label="Welcome steps">
              <li className={step === 'samples' ? 'font-medium text-ink' : 'text-accent'}>1 · Samples</li>
              <li aria-hidden="true" className="h-px w-7 bg-line-strong" />
              <li className={step === 'key' ? 'font-medium text-ink' : 'text-muted'}>2 · Your AI key</li>
            </ol>
          )}
          <button
            onClick={() => leave('/')}
            className={`${showSteps ? 'ml-6 sm:ml-8' : 'ml-auto'} py-2 text-sm font-medium text-muted hover:text-ink`}
          >
            Skip
          </button>
        </div>
      </header>
      {step === 'key' ? (
        <KeySetup onDone={() => leave('/new')} onLater={() => leave('/')} onBack={() => setStep('samples')} />
      ) : (
        samplesView()
      )}
      {reading && <Reader sample={reading} onClose={() => setReading(null)} />}
    </div>
  )

  function samplesView() {
    return (
      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col px-6 py-10 sm:py-14">
        <div className="mx-auto max-w-2xl space-y-3 text-center">
          <p className="text-xs font-medium uppercase tracking-[0.08em] text-muted">
            {browse ? 'Samples' : `Welcome${user!.email ? `, ${user!.email.split('@')[0]}` : ''}`}
          </p>
          <h1 className="font-serif text-4xl font-semibold leading-tight sm:text-5xl">See what Blog Agent writes</h1>
          <p className="text-muted">
            {SAMPLES.length === 1 ? 'A blog' : `${SAMPLES.length} blogs`} the agent researched and drafted. Slide
            through them and open one to read it in full{browse ? '.' : ', or skip and start your own.'}
          </p>
        </div>

        <div className="mt-10 flex items-center gap-4">
          <ArrowButton direction="previous" disabled={active === 0} onClick={() => go(active - 1)} />
          <div
            ref={track}
            className="flex min-w-0 flex-1 snap-x snap-mandatory gap-5 overflow-x-auto scroll-smooth pb-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
          >
            {SAMPLES.map((sample, i) => (
              <article
                key={sample.id}
                onClick={() => setActive(i)}
                className={`flex w-[85%] shrink-0 snap-center flex-col overflow-hidden rounded-2xl border bg-surface transition-shadow sm:w-[calc((100%-2.5rem)/3)] ${
                  active === i ? 'border-2 border-accent shadow-xl shadow-ink/5' : 'border-line'
                }`}
              >
                <div className={`flex h-28 flex-col justify-between p-5 ${TINTS[i % TINTS.length]}`}>
                  <span className="text-[11px] font-semibold uppercase tracking-[0.06em]">{sample.tag ?? 'Sample'}</span>
                  <span className="font-serif text-sm text-muted">
                    Sample {i + 1} of {SAMPLES.length}
                  </span>
                </div>
                <div className="flex flex-1 flex-col gap-3 p-5">
                  <h2 className="font-serif text-[22px] font-semibold leading-snug">{sample.title}</h2>
                  <p className="line-clamp-4 font-serif text-[15px] leading-relaxed text-ink/80">{sample.preview}</p>
                  <div className="mt-auto flex items-center justify-between border-t border-line pt-3 text-xs text-faint">
                    <span>
                      {sample.sections > 0 && `${sample.sections} section${sample.sections > 1 ? 's' : ''} · `}
                      {sample.minutes} min read
                    </span>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        setReading(sample)
                      }}
                      className="py-1 text-sm font-medium text-accent hover:underline"
                    >
                      Read sample
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
          <ArrowButton direction="next" disabled={active === SAMPLES.length - 1} onClick={() => go(active + 1)} />
        </div>

        {SAMPLES.length > 1 && (
          <div className="mt-6 flex justify-center gap-2">
            {SAMPLES.map((s, i) => (
              <button
                key={s.id}
                onClick={() => go(i)}
                aria-label={`Show sample ${i + 1}`}
                aria-current={active === i}
                className={`h-2 rounded-full transition-all ${active === i ? 'w-6 bg-accent' : 'w-2 bg-line-strong'}`}
              />
            ))}
          </div>
        )}

        <div className="mt-auto flex flex-col-reverse gap-3 border-t border-line pt-6 sm:mt-12 sm:flex-row sm:justify-end">
          {browse ? (
            <Button onClick={() => navigate('/new')}>Start a new blog</Button>
          ) : (
            <>
              <Button variant="secondary" onClick={() => (needsKey ? setStep('key') : leave('/'))}>
                Skip
              </Button>
              <Button onClick={next}>{needsKey ? 'Next: connect your AI' : 'Start my first blog'}</Button>
            </>
          )}
        </div>
        {browse && reading && <Reader sample={reading} onClose={() => setReading(null)} />}
      </main>
    )
  }
}

function ArrowButton(props: { direction: 'previous' | 'next'; disabled: boolean; onClick: () => void }) {
  return (
    <button
      onClick={props.onClick}
      disabled={props.disabled}
      aria-label={props.direction === 'next' ? 'Next sample' : 'Previous sample'}
      className="hidden h-11 w-11 shrink-0 items-center justify-center rounded-full border border-line-strong bg-surface text-ink hover:bg-paper disabled:opacity-30 sm:flex"
    >
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth={2} aria-hidden="true">
        <path d={props.direction === 'next' ? 'm9 18 6-6-6-6' : 'm15 18-6-6 6-6'} />
      </svg>
    </button>
  )
}

/** The full sample, rendered from its Markdown, in a reading overlay. */
function Reader({ sample, onClose }: { sample: Sample; onClose: () => void }) {
  const html = useMemo(
    () => ({ __html: DOMPurify.sanitize(marked.parse(sample.markdown, { async: false }) as string) }),
    [sample],
  )

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [onClose])

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={sample.title}
      onClick={onClose}
      className="fixed inset-0 z-50 flex justify-center overflow-y-auto bg-ink/40 p-4 sm:p-10"
    >
      <div onClick={(e) => e.stopPropagation()} className="relative h-fit w-full max-w-3xl rounded-2xl bg-surface px-6 py-10 sm:px-14">
        <button
          onClick={onClose}
          aria-label="Close"
          className="absolute right-4 top-4 rounded-full p-2 text-muted hover:bg-line/60 hover:text-ink"
        >
          <XIcon className="h-4 w-4" />
        </button>
        <article
          dangerouslySetInnerHTML={html}
          className="prose prose-lg prose-stone mx-auto font-serif prose-headings:font-serif prose-headings:tracking-tight prose-a:text-accent"
        />
      </div>
    </div>
  )
}