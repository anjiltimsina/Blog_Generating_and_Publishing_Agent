import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { GoogleButton } from '../components/GoogleButton'
import { Button, ErrorText, inputClass } from '../components/ui'

export function LoginPage() {
  const { user, login, googleLogin } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function attempt(action: () => Promise<void>) {
    setError('')
    setBusy(true)
    try {
      await action()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed')
    } finally {
      setBusy(false)
    }
  }

  function submit(e: FormEvent) {
    e.preventDefault()
    attempt(() => login(email, password))
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between border-r border-line bg-surface p-12 lg:flex">
        <span className="font-serif text-xl font-semibold">Blog Agent</span>
        <div className="max-w-md space-y-4">
          <p className="font-serif text-4xl leading-tight">Research, write and publish, with you as the editor.</p>
          <p className="text-muted">
            The agent plans each section, researches it, and drafts the post. You approve the plan, circle what to
            change, and decide where it goes.
          </p>
        </div>
        <span className="text-xs text-faint">Drafts are saved to your account.</span>
      </div>
      <div className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm space-y-6">
          <div className="space-y-1">
            <h1 className="font-serif text-3xl font-semibold">Sign in or create an account</h1>
            <p className="text-sm text-muted">New here? Continuing with Google creates your account.</p>
          </div>

          <GoogleButton onCredential={(credential) => attempt(() => googleLogin(credential))} />

          <div className="flex items-center gap-3 text-xs text-faint">
            <span className="h-px flex-1 bg-line" />
            or with email
            <span className="h-px flex-1 bg-line" />
          </div>

          <form onSubmit={submit} className="space-y-4">
            <label className="block space-y-1.5 text-sm font-medium">
              <span>Email</span>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className={inputClass} />
            </label>
            <label className="block space-y-1.5 text-sm font-medium">
              <span>Password</span>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={inputClass}
              />
            </label>
            <ErrorText>{error}</ErrorText>
            <Button disabled={busy} className="w-full">
              {busy ? 'Signing in…' : 'Sign in'}
            </Button>
          </form>
        </div>
      </div>
    </div>
  )
}