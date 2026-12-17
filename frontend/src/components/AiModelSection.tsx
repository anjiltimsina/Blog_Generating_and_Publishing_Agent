// Accounts page: the writing model (required) and the image model (optional).
import { useEffect, useState, type ReactNode } from 'react'
import { deleteAi, deleteImageAi, getAi, getImageAi, type AiSettings, type ImageSettings } from '../lib/api'
import { ModelPicker } from './ModelPicker'
import { Button, ErrorText } from './ui'

const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

export function AiModelSection() {
  const [ai, setAi] = useState<AiSettings | null>(null)
  const [image, setImage] = useState<ImageSettings | null>(null)
  const [editing, setEditing] = useState<'writing' | 'image' | null>(null)
  const [error, setError] = useState('')

  const loadImage = () =>
    getImageAi()
      .then(setImage)
      .catch((e) => setError(e.message))
  useEffect(() => {
    getAi()
      .then(setAi)
      .catch((e) => setError(e.message))
    loadImage()
  }, [])

  if (error) return <ErrorText>{error}</ErrorText>
  if (!ai || !image) return <p className="py-6 text-sm text-muted">Loading…</p>

  const writingProvider = ai.connected ? ai.provider : undefined

  return (
    <div className="space-y-10 py-6">
      <section className="space-y-4">
        <Heading title="Writing model" badge="Required">
          Plans, researches and writes every blog. Billed to your own key.
        </Heading>
        {ai.connected && editing !== 'writing' ? (
          <ConnectedCard
            title={
              <>
                {ai.provider_name} · <span className="font-mono text-[13px]">{ai.model}</span>
              </>
            }
            detail={`Key ending ••••${ai.key_hint} · checked ${formatDate(ai.checked_at)}`}
            confirmText="New blogs can't start until you add a key again."
            onChange={() => setEditing('writing')}
            onDelete={async () => {
              await deleteAi()
              setAi({ connected: false })
              loadImage() // an image model sharing this key stops working
            }}
          />
        ) : (
          <div className="rounded-lg border border-line bg-surface p-5">
            <ModelPicker
              kind="writing"
              current={ai.connected ? ai : null}
              onSaved={(next) => {
                setAi(next)
                setEditing(null)
                loadImage()
              }}
              actions={
                ai.connected && (
                  <Button type="button" variant="ghost" onClick={() => setEditing(null)}>
                    Cancel
                  </Button>
                )
              }
            />
          </div>
        )}
      </section>

      <section className="space-y-4">
        <Heading title="Image model" badge="Optional">
          Draws the pictures inside your blogs. Only Google Gemini and OpenAI make images. Leave it empty for text-only
          blogs.
        </Heading>
        {editing === 'image' ? (
          <div className="rounded-lg border border-line bg-surface p-5">
            <ModelPicker
              kind="image"
              current={image.connected ? image : null}
              writingProvider={writingProvider}
              preferSameKey
              onSaved={(next) => {
                setImage(next)
                setEditing(null)
              }}
              actions={
                <Button type="button" variant="ghost" onClick={() => setEditing(null)}>
                  Cancel
                </Button>
              }
            />
          </div>
        ) : image.connected ? (
          <ConnectedCard
            title={
              <>
                {image.provider_name} · <span className="font-mono text-[13px]">{image.model}</span>
              </>
            }
            detail={
              image.same_key
                ? `Uses your writing key · checked ${formatDate(image.checked_at)}`
                : `Key ending ••••${image.key_hint} · checked ${formatDate(image.checked_at)}`
            }
            problem={image.problem}
            confirmText="New blogs will be text only."
            deleteLabel={image.same_key ? 'Remove' : 'Delete key'}
            onChange={() => setEditing('image')}
            onDelete={async () => {
              await deleteImageAi()
              setImage({ connected: false })
            }}
          />
        ) : (
          <div className="flex flex-wrap items-center gap-4 rounded-lg border border-dashed border-line-strong bg-surface px-5 py-4">
            <div className="min-w-0 flex-1 text-sm">
              <p className="font-medium">Not set: your blogs are text only</p>
              <p className="mt-0.5 text-xs text-muted">
                That’s fine. Everything works with just the writing model. Add one only if you have a Gemini or OpenAI
                key and want pictures.
              </p>
            </div>
            <Button variant="secondary" onClick={() => setEditing('image')}>
              Add image model
            </Button>
          </div>
        )}
      </section>
    </div>
  )
}

function Heading({ title, badge, children }: { title: string; badge: 'Required' | 'Optional'; children: ReactNode }) {
  return (
    <div className="border-b border-line pb-3">
      <h2 className="flex items-center gap-3 font-serif text-2xl font-semibold">
        {title}
        <span
          className={`rounded-full border px-2 py-0.5 font-sans text-[11px] font-semibold uppercase tracking-[0.06em] ${
            badge === 'Required' ? 'border-accent/30 text-accent' : 'border-line-strong text-muted'
          }`}
        >
          {badge}
        </span>
      </h2>
      <p className="mt-1 text-sm text-muted">{children}</p>
    </div>
  )
}

function ConnectedCard(props: {
  title: ReactNode
  detail: string
  problem?: string | null
  confirmText: string
  deleteLabel?: string
  onChange: () => void
  onDelete: () => Promise<void>
}) {
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const deleteLabel = props.deleteLabel ?? 'Delete key'

  async function remove() {
    setBusy(true)
    setError('')
    try {
      await props.onDelete()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not delete')
      setBusy(false)
    }
  }

  return (
    <div
      className={`rounded-lg border px-5 py-4 ${props.problem ? 'border-amber-200 bg-amber-50/60' : 'border-accent/20 bg-accent-soft'}`}
    >
      <div className="flex flex-wrap items-center gap-4">
        <div className="min-w-0 flex-1 text-sm">
          <p>
            <span className={`font-medium ${props.problem ? 'text-amber-800' : 'text-accent'}`}>
              {props.problem ? 'Not working' : 'Connected'}
            </span>{' '}
            · {props.title}
          </p>
          <p className="mt-1 text-muted">{props.problem ?? props.detail}</p>
        </div>
        {!confirming && (
          <div className="flex gap-2">
            <Button variant="secondary" onClick={props.onChange}>
              Change
            </Button>
            <Button variant="danger" onClick={() => setConfirming(true)}>
              {deleteLabel}
            </Button>
          </div>
        )}
      </div>
      {confirming && (
        <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-accent/15 pt-4 text-sm">
          <span className="font-medium">{deleteLabel}?</span>
          <span className="text-faint">It is removed from Blog Agent at once. {props.confirmText}</span>
          <div className="flex w-full gap-2 sm:ml-auto sm:w-auto">
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>
              Cancel
            </Button>
            <Button variant="destructive" disabled={busy} onClick={remove}>
              {busy ? 'Deleting…' : deleteLabel}
            </Button>
          </div>
        </div>
      )}
      <ErrorText>{error}</ErrorText>
    </div>
  )
}