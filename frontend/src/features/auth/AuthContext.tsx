import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { setUnauthorizedHandler, tokenStore } from '../../api/client'
import { auth } from '../../api/endpoints'
import type { User } from '../../api/types'

interface AuthState {
  user: User | null
  ready: boolean
  login: (email: string, password: string) => Promise<void>
  /** Logs out; `notice` is shown once on the login page (e.g. "account deleted"). */
  logout: (notice?: string) => void
  notice: string | null
  setUser: (u: User) => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [ready, setReady] = useState(() => !tokenStore.get())

  const [notice, setNotice] = useState<string | null>(null)

  const logout = useCallback((message?: string) => {
    tokenStore.clear()
    setNotice(message ?? null)
    setUser(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))
    if (!tokenStore.get()) return
    auth
      .me()
      .then(setUser)
      .catch(() => tokenStore.clear())
      .finally(() => setReady(true))
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await auth.login(email, password)
    tokenStore.set(access_token)
    setNotice(null)
    setUser(await auth.me())
  }, [])

  const value = useMemo(
    () => ({ user, ready, login, logout, notice, setUser }),
    [user, ready, login, logout, notice],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth outside AuthProvider')
  return ctx
}
