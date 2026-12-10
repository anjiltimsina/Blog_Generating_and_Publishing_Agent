import { useEffect, useRef, useState } from 'react'
import { getAuthConfig } from '../lib/api'

// the small part of Google Identity Services this app uses
type GoogleId = {
  initialize: (options: { client_id: string; callback: (r: { credential: string }) => void; ux_mode?: string }) => void
  renderButton: (parent: HTMLElement, options: Record<string, string | number>) => void
}
declare global {
  interface Window {
    google?: { accounts: { id: GoogleId } }
  }
}

let script: Promise<void> | null = null
function loadGoogleScript(): Promise<void> {
  script ??= new Promise((resolve, reject) => {
    const tag = document.createElement('script')
    tag.src = 'https://accounts.google.com/gsi/client'
    tag.async = true
    tag.onload = () => resolve()
    tag.onerror = () => reject(new Error('Could not load Google sign-in'))
    document.head.appendChild(tag)
  })
  return script
}

/**
 * Google's own "Continue with Google" button. Renders nothing when the server has no
 * Google client ID, so email sign-in keeps working on its own.
 */
export function GoogleButton({ onCredential }: { onCredential: (credential: string) => void }) {
  const slot = useRef<HTMLDivElement>(null)
  const callback = useRef(onCredential)
  useEffect(() => {
    callback.current = onCredential
  }, [onCredential])
  const [available, setAvailable] = useState<boolean | null>(null)

  useEffect(() => {
    let cancelled = false
    getAuthConfig()
      .then(async ({ google_client_id }) => {
        if (!google_client_id) return setAvailable(false)
        await loadGoogleScript()
        if (cancelled || !slot.current || !window.google) return
        window.google.accounts.id.initialize({
          client_id: google_client_id,
          callback: (response) => callback.current(response.credential),
        })
        window.google.accounts.id.renderButton(slot.current, {
          theme: 'outline',
          size: 'large',
          text: 'continue_with',
          shape: 'rectangular',
          logo_alignment: 'center',
          width: slot.current.offsetWidth || 360,
        })
        setAvailable(true)
      })
      .catch(() => setAvailable(false))
    return () => {
      cancelled = true
    }
  }, [])

  if (available === false) return null
  return <div ref={slot} className="flex min-h-11 w-full justify-center" />
}