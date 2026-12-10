import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { Button, ErrorText, inputClass } from '../components/ui'

export function LoginPage() {
  const { user, login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email, password)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between border-r border-line bg-surface p-12 lg:flex">
        <span className="font-serif text-xl font-semibold">Blog Agent</span>
        <div className="max-w-md space-y-4">
          <p className="font-serif text-4xl leading-tight">Research, write and publish, with you as the editor.</p>
          <p className="text-muted">
            The agent plans each section, researches it, and drafts the post. You approve the plan, mark what to
            change, and decide where it goes.
          </p>
        </div>
        <span className="text-xs text-faint">Drafts are saved to your account.</span>
      </div>
      <div className="flex items-center justify-center px-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-6">
          <div className="space-y-1">
            <h1 className="font-serif text-3xl font-semibold">Sign in</h1>
            <p className="text-sm text-muted">Use the account you were invited with.</p>
          </div>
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
  )
}