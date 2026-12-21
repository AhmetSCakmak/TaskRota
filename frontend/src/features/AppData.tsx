import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { groups as groupsApi, requests } from '../api/endpoints'
import type { GroupSummary } from '../api/types'

interface AppData {
  groups: GroupSummary[]
  pendingRequests: number
  refresh: () => Promise<void>
}

const Ctx = createContext<AppData | null>(null)

/** The navigation data: the user's groups and the swap-request badge (FR-56, FR-29). */
export function AppDataProvider({ children }: { children: ReactNode }) {
  const [groups, setGroups] = useState<GroupSummary[]>([])
  const [pendingRequests, setPending] = useState(0)

  const refresh = useCallback(async () => {
    const [g, c] = await Promise.all([groupsApi.mine(), requests.count()])
    setGroups(g)
    setPending(c.pending)
  }, [])

  useEffect(() => {
    let live = true
    const load = () =>
      Promise.all([groupsApi.mine(), requests.count()])
        .then(([g, c]) => {
          if (!live) return
          setGroups(g)
          setPending(c.pending)
        })
        .catch(() => {})
    void load()
    const t = setInterval(load, 60000)
    return () => {
      live = false
      clearInterval(t)
    }
  }, [])

  const value = useMemo(() => ({ groups, pendingRequests, refresh }), [groups, pendingRequests, refresh])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAppData() {
  const c = useContext(Ctx)
  if (!c) throw new Error('useAppData outside AppDataProvider')
  return c
}
