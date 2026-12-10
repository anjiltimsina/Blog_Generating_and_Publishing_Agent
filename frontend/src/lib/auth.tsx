import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import {
  getMe,
  login as apiLogin,
  loginWithGoogle,
  markSamplesSeen,
  setUnauthorizedHandler,
  tokenStore,
  type Me,
} from './api'

type Auth = {
  user: Me | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  googleLogin: (credential: string) => Promise<void>
  finishWelcome: () => Promise<void>
  logout: () => void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))
    if (!tokenStore.get()) {
      setLoading(false)
      return
    }
    getMe()
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    await apiLogin(email, password)
    setUser(await getMe())
  }, [])

  const googleLogin = useCallback(async (credential: string) => {
    await loginWithGoogle(credential)
    setUser(await getMe())
  }, [])

  /** The welcome samples are shown once per account; remember that they were seen. */
  const finishWelcome = useCallback(async () => {
    setUser((u) => (u ? { ...u, seen_samples: true } : u))
    await markSamplesSeen().catch(() => undefined) // not worth blocking the user over
  }, [])

  return (
    <AuthContext.Provider value={{ user, loading, login, googleLogin, finishWelcome, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>')
  return auth
}