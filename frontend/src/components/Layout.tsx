import { Link, NavLink, Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const navClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-1.5 text-sm ${isActive ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'}`

/** Wraps every signed-in page; sends signed-out visitors to /login. */
export function Layout() {
  const { user, loading, logout } = useAuth()

  if (loading) return <p className="p-8 text-slate-500">Loading…</p>
  if (!user) return <Navigate to="/login" replace />

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center gap-4 px-4 py-3">
          <Link to="/" className="font-semibold">
            Blog Agent
          </Link>
          <nav className="flex gap-1">
            <NavLink to="/" end className={navClass}>
              My blogs
            </NavLink>
            <NavLink to="/new" className={navClass}>
              New blog
            </NavLink>
                        <NavLink to="/accounts" className={navClass}>
              Accounts
            </NavLink>
          </nav>
          <div className="ml-auto flex items-center gap-3 text-sm text-slate-600">
            <span>{user.email}</span>
            <button onClick={logout} className="rounded-md px-2 py-1 hover:bg-slate-100">
              Log out
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}