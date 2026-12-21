import { useState } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'
import { useAppData } from '../features/AppData'
import { cx } from '../lib/style'

const navCls = ({ isActive }: { isActive: boolean }) =>
  cx(
    'flex items-center justify-between rounded-lg px-3 py-2',
    isActive ? 'bg-brand-light font-semibold text-brand-dark' : 'hover:bg-gray-100',
  )

export default function Layout() {
  const { user, logout } = useAuth()
  const { groups, pendingRequests } = useAppData()
  const [open, setOpen] = useState(false)

  return (
    <div className="min-h-screen md:flex">
      <div className="flex items-center justify-between border-b border-line bg-white px-4 py-3 md:hidden">
        <Link to="/" className="text-xl font-bold text-brand">TaskRota</Link>
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="rounded border border-line px-3 py-1">
          Menu
        </button>
      </div>
      <nav
        aria-label="Main"
        className={cx(
          'flex-col border-r border-line bg-white p-4 md:sticky md:top-0 md:flex md:h-screen md:w-64 md:shrink-0',
          open ? 'flex' : 'hidden',
        )}
        onClick={(e) => (e.target as HTMLElement).closest('a') && setOpen(false)}
      >
        <Link to="/" className="mb-6 hidden px-3 text-2xl font-bold text-brand md:block">TaskRota</Link>
        <div className="flex flex-col gap-1">
          <NavLink to="/" end className={navCls}>My jobs</NavLink>
          <NavLink to="/calendar" className={navCls}>My calendar</NavLink>
          <NavLink to="/history" className={navCls}>History &amp; stats</NavLink>
          <NavLink to="/requests" className={navCls}>
            Swap requests
            {pendingRequests > 0 && (
              <span aria-label={`${pendingRequests} waiting`} className="rounded-full bg-red-700 px-2 text-sm font-semibold text-white">
                {pendingRequests}
              </span>
            )}
          </NavLink>
        </div>
        <div className="mt-6 mb-1 flex items-center justify-between px-3 text-sm text-muted">
          My groups
          <Link to="/groups/new" aria-label="Create a group" className="rounded border border-line px-2 hover:bg-gray-100">+</Link>
        </div>
        <div className="flex flex-col gap-1">
          {groups.map((g) => (
            <NavLink key={g.group_id} to={`/groups/${g.group_id}`} className={navCls}>
              <span className="truncate">
                {g.name}
                {g.is_new && <span className="ml-2 rounded bg-amber-100 px-1.5 text-xs text-amber-800">new</span>}
              </span>
              <span className="text-sm text-muted">{g.member_count}</span>
            </NavLink>
          ))}
          <NavLink to="/groups/join" className="px-3 py-2 text-brand hover:underline">Join group</NavLink>
        </div>
        <div className="mt-auto border-t border-line px-3 pt-4">
          <div className="font-semibold">{user?.first_name}</div>
          <div className="text-sm text-muted">
            <Link to="/profile" className="hover:underline">Profile</Link>
            {' · '}
            <Link to="/help" className="hover:underline">Help</Link>
            {' · '}
            <button type="button" onClick={() => logout()} className="hover:underline">Log out</button>
          </div>
        </div>
      </nav>
      <main className="mx-auto w-full min-w-0 max-w-6xl flex-1 p-4 md:p-8">
        <Outlet />
      </main>
    </div>
  )
}
