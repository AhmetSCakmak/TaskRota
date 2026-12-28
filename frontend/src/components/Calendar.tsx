import { useEffect, useState } from 'react'
import type { Instance } from '../api/types'
import { addDays, dayLabel, isoDate, localDate, monthLabel, sameDay, startOfWeek, time } from '../lib/dates'
import { Button, Segmented } from './ui'
import { cx, groupTone } from '../lib/style'

type View = 'month' | 'week'

const toneCls: Record<string, string> = {
  blue: 'bg-sky-100 text-sky-900',
  amber: 'bg-amber-100 text-amber-900',
  purple: 'bg-violet-100 text-violet-900',
  green: 'bg-emerald-100 text-emerald-900',
  red: 'bg-rose-100 text-rose-900',
}

/**
 * Month and week calendar (FR-57, FR-58). `load` fetches the turns for a date range.
 * Where there is no room for seven columns (phones), the days become a list; empty days of a
 * month are then left out.
 * mode "group": own turns blue, others grey. mode "groups": one colour per group.
 */
export default function Calendar({
  load,
  viewerId,
  mode,
  reloadKey,
}: {
  load: (from: string, to: string) => Promise<Instance[]>
  viewerId: number
  mode: 'group' | 'groups'
  reloadKey?: unknown
}) {
  const today = new Date()
  const [view, setView] = useState<View>('month')
  const [anchor, setAnchor] = useState(today)
  const [items, setItems] = useState<Instance[]>([])
  const [error, setError] = useState(false)

  const first = view === 'month' ? startOfWeek(new Date(anchor.getFullYear(), anchor.getMonth(), 1)) : startOfWeek(anchor)
  const days = view === 'month' ? 42 : 7
  const from = isoDate(first)
  const to = isoDate(addDays(first, days - 1))

  useEffect(() => {
    let live = true
    load(from, to)
      .then((r) => live && (setItems(r), setError(false)))
      .catch(() => live && setError(true))
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [from, to, reloadKey])

  const move = (n: number) => {
    const d = new Date(anchor)
    if (view === 'month') d.setMonth(d.getMonth() + n, 1)
    else d.setDate(d.getDate() + 7 * n)
    setAnchor(d)
  }

  const shown = items.filter((i) => view === 'week' || i.frequency !== 'daily')
  const hasDaily = items.some((i) => i.frequency === 'daily')

  function chip(i: Instance) {
    const mine = i.assignee?.user_id === viewerId
    const done = i.status === 'done'
    const open = !i.assignee
    let cls = 'bg-gray-100 text-gray-800'
    if (mode === 'groups') cls = toneCls[groupTone(i.group_id)]
    else if (mine) cls = 'bg-sky-100 text-sky-900'
    if (i.is_overdue) cls = 'bg-red-100 font-semibold text-red-800'
    return (
      <li
        key={i.instance_id}
        className={cx('rounded wrap-break-word px-1.5 py-0.5 @xl:px-1 @3xl:px-1.5 text-sm leading-snug', cls, done && 'line-through opacity-70', open && 'border border-dashed border-gray-400 bg-white')}
        title={`${i.title} · ${i.group_name} · ${time(localDate(i.due_local))}`}
      >
        {view === 'week' && <span className="mr-1 text-xs">{time(localDate(i.due_local))}</span>}
        {i.title} · {open ? 'open' : i.assignee!.first_name}
      </li>
    )
  }

  const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
  const title = view === 'month' ? monthLabel(anchor) : `${first.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })} – ${addDays(first, 6).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}`

  return (
    <div className="@container">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex w-full items-center gap-2 @xl:w-auto">
          <Button size="sm" aria-label="Previous" onClick={() => move(-1)}>‹</Button>
          <h3 className="min-w-0 flex-1 text-center text-lg leading-tight font-semibold @xl:min-w-44" aria-live="polite">{title}</h3>
          <Button size="sm" aria-label="Next" onClick={() => move(1)}>›</Button>
          <Button size="sm" onClick={() => setAnchor(new Date())}>Today</Button>
        </div>
        <Segmented label="Calendar view" value={view} onChange={setView} options={[{ value: 'month', label: 'Month' }, { value: 'week', label: 'Week' }]} />
      </div>
      {error && <p className="text-red-700" role="alert">The calendar could not be loaded.</p>}
      <div>
        <div className="grid border-t border-l border-line @xl:grid-cols-7">
          {weekdays.map((w) => <div key={w} className="hidden @xl:block border-r border-b border-line bg-gray-50 px-2 py-1 text-sm font-semibold">{w}</div>)}
          {Array.from({ length: days }, (_, n) => {
            const d = addDays(first, n)
            const inMonth = view === 'week' || d.getMonth() === anchor.getMonth()
            const isToday = sameDay(d, today)
            const dayItems = shown.filter((i) => sameDay(localDate(i.due_local), d))
            return (
              <div key={n} className={cx('min-w-0 border-r border-b border-line p-1.5 @xl:p-1 @3xl:p-1.5', view === 'month' ? '@xl:min-h-24' : '@xl:min-h-48', view === 'month' && !isToday && dayItems.length === 0 && 'hidden @xl:block', !inMonth && 'bg-gray-50 text-muted', isToday && 'outline-2 -outline-offset-2 outline-brand')}>
                <div className="mb-1 text-sm">
                  <span className="font-semibold @xl:hidden">{dayLabel(d)}</span>
                  <span className="hidden @xl:inline">{d.getDate() === 1 || n === 0 ? d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) : d.getDate()}</span>
                  {isToday && ' · today'}
                </div>
                <ul className="flex flex-col gap-1">{dayItems.map(chip)}</ul>
              </div>
            )
          })}
        </div>
      </div>
      {!error && shown.length === 0 && <p className="mt-3 text-muted @xl:hidden">No jobs in this {view}.</p>}
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        {mode === 'group' && <span className="rounded bg-sky-100 px-2 text-sky-900">Your turn</span>}
        {mode === 'group' && <span className="rounded bg-gray-100 px-2">Other member</span>}
        <span className="rounded bg-red-100 px-2 font-semibold text-red-800">Overdue</span>
        <span className="rounded border border-dashed border-gray-400 px-2">Open</span>
        <span className="line-through opacity-70">Done</span>
        {view === 'month' && hasDaily && <span className="text-muted">Daily jobs are not shown in the month view.</span>}
      </div>
    </div>
  )
}
