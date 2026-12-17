// Welcome step 2: connect the writing model before the first blog, and optionally let the
// same key draw pictures. Shown only to users who have no writing key yet.
import { useState } from 'react'
import type { AiSettings } from '../lib/api'
import { canDraw } from '../lib/providers'
import { ModelPicker } from './ModelPicker'
import { Button } from './ui'

export function KeySetup(props: { onDone: () => void; onLater: () => void; onBack?: () => void }) {
  const [provider, setProvider] = useState('anthropic')
  const [alsoImages, setAlsoImages] = useState(false)
  const [writing, setWriting] = useState<Extract<AiSettings, { connected: true }> | null>(null)

  const later = (
    <Button type="button" variant="secondary" onClick={props.onLater}>
      Skip for now
    </Button>
  )
  
  return (
    <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-6 py-10 sm:py-12">
      <div className="space-y-3">
        <p className="text-xs font-medium uppercase tracking-[0.08em] text-muted">Optional · you can do this later</p>
                {writing && alsoImages ? (
          <>
            <h1 className="font-serif text-4xl font-semibold leading-tight">Pick the model that draws</h1>
            <p className="max-w-2xl text-muted">
              Your {writing.provider_name} key is saved. Choose which of its models makes the pictures, or skip and
              keep your blogs text only.
            </p>
          </>
        ) : (
          <>
            <h1 className="font-serif text-4xl font-semibold leading-tight">Blog Agent runs on your own key, so you only pay your provider for what you use. You can skip this and
              look around first; you’ll only need a key when you create a blog, and you can add it any time on
              Accounts.</h1>
            <p className="max-w-2xl text-muted">
              Blog Agent runs on your own key, so you only pay your provider for what you use. One writing key is all
              you need; images are optional. You can change or delete it later on Accounts.
            </p>
          </>
        )}
      </div>

      <div className="mt-8 rounded-lg border border-line bg-surface p-5 sm:p-6">
        {writing && alsoImages ? (
          <ModelPicker
            key="image"
            kind="image"
            current={null}
            writingProvider={writing.provider}
            preferSameKey
            saveLabel="Save and start my first blog"
            onSaved={props.onDone}
            actions={
              <button type="button" onClick={props.onDone} className="px-2 text-sm text-muted underline hover:text-ink">
                Skip images
              </button>
            }
          />
        ) : (
          <ModelPicker
            key="writing"
            kind="writing"
            current={null}
            onProviderChange={setProvider}
            saveLabel={alsoImages && canDraw(provider) ? 'Test and save' : 'Test, save and start my first blog'}
            extra={
              <label
                className={`flex items-start gap-3 rounded-md border border-line px-4 py-3 text-sm ${
                  canDraw(provider) ? '' : 'text-faint'
                }`}
              >
                <input
                  type="checkbox"
                  checked={alsoImages && canDraw(provider)}
                  disabled={!canDraw(provider)}
                  onChange={(e) => setAlsoImages(e.target.checked)}
                  className="mt-0.5 accent-accent"
                />
                <span>
                  <span className="font-medium">Also make images with this key</span>{' '}
                  <span className="text-faint">(optional)</span>
                  <span className="block text-xs text-faint">
                    {canDraw(provider)
                      ? 'Leave it off for text-only blogs. You pick the image model next.'
                      : 'Claude and Cerebras write only. You can add a Gemini or OpenAI key for pictures later on Accounts.'}
                  </span>
                </span>
              </label>
            }
            onSaved={(saved) => {
              if (!saved.connected) return
              if (alsoImages && canDraw(saved.provider)) setWriting(saved)
              else props.onDone()
            }}
            actions={later}
          />
        )}
      </div>

      {props.onBack && !writing && (
        <div className="mt-auto pt-8">
          <Button variant="ghost" onClick={props.onBack}>
            Back to samples
          </Button>
        </div>
      )}
    </main>
  )
}