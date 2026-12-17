import { Link, NavLink, Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { SAMPLES } from '../lib/samples'

const NAV = [
  { to: '/', label: 'My blogs', end: true },
  { to: '/new', label: 'New blog', end: false },
  // the sample blogs stay one click away after the welcome screens
  ...(SAMPLES.length ? [{ to: '/samples', label: 'Samples', end: false }] : []),
  { to: '/accounts', label: 'Accounts', end: false },
]

const linkClass = ({ isActive }: { isActive: boolean }) =>
  `border-b-2 py-5 text-sm transition-colors ${
    isActive ? 'border-accent text-ink' : 'border-transparent text-muted hover:text-ink'
  }`

/** Editorial shell: a quiet top bar, then a centred column. */
export function Layout() {
  const { user, loading, logout } = useAuth()

  if (loading) return <p className="p-10 text-muted">Loading…</p>
  if (!user) return <Navigate to="/login" replace />
    // first sign-in: show the sample blogs once (skipped when there are no sample files)
  if (!user.seen_samples && SAMPLES.length > 0) return <Navigate to="/welcome" replace />

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-8 px-6">
          <Link to="/" className="py-4 font-serif text-xl font-semibold tracking-tight">
            Blog Agent
          </Link>
          <nav className="flex gap-6">
            {NAV.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={linkClass}>
                {item.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-4 py-4 text-sm text-muted">
            <span className="hidden sm:inline">{user.email}</span>
            <button onClick={logout} className="hover:text-ink">
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-12">
        <Outlet />
      </main>
    </div>
  )
}