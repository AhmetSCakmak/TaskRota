import { useEffect, useState } from 'react'
import { history } from '../api/endpoints'
import type { Period } from '../api/endpoints'
import type { HistoryItem } from '../api/types'
import { Alert, Badge, Button, Card, Empty, Input, Loading, PageHeader, Segmented, Select, Stat } from '../components/ui'
import { useAuth } from '../features/auth/AuthContext'
import { useAppData } from '../features/AppData'
import { dateTime, lateLabel, percent, utcDate } from '../lib/dates'
import { useLoad } from '../lib/useLoad'

const PERIODS = [
  { value: '7', label: '7 days' },
  { value: '30', label: '30 days' },
  { value: '90', label: '90 days' },
  { value: 'custom', label: 'Custom' },
] as const

/** FR-24, FR-25. */
export default function HistoryPage() {
  const { groups } = useAppData()
  const [picked, setGid] = useState<number | undefined>()
  const gid = picked ?? groups[0]?.group_id
  const [days, setDays] = useState<'7' | '30' | '90' | 'custom'>('30')
  const [range, setRange] = useState({ from: '', to: '' })
  const rangeOk = !!range.from && !!range.to && range.from <= range.to
  const period: Period | null =
    days !== 'custom' ? { days: Number(days) } : rangeOk ? { from: range.from, to: range.to } : null
  const key = JSON.stringify(period)
  const [who, setWho] = useState<'all' | 'me'>('all')

  if (!groups.length) return <><PageHeader title="History & stats" /><Empty>Join or create a group first.</Empty></>
  if (gid === undefined) return <Loading />

  return (
    <>
      <PageHeader title="History & stats" />
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <Select aria-label="Group" className="w-60" value={gid} onChange={(e) => setGid(Number(e.target.value))}>
          {groups.map((g) => <option key={g.group_id} value={g.group_id}>{g.name}</option>)}
        </Select>
        <Segmented label="Period" value={days} onChange={setDays} options={[...PERIODS]} />
        {days === 'custom' && (
          <div className="grid w-full grid-cols-[auto_minmax(0,1fr)] items-center gap-2 sm:flex sm:w-auto">
            <label htmlFor="range-from">From</label>
            <Input id="range-from" type="date" className="sm:w-auto" value={range.from} onChange={(e) => setRange({ ...range, from: e.target.value })} />
            <label htmlFor="range-to">to</label>
            <Input id="range-to" type="date" className="sm:w-auto" value={range.to} onChange={(e) => setRange({ ...range, to: e.target.value })} />
          </div>
        )}
      </div>
      {!period ? (
        <p className="text-muted">Choose a start and an end date.</p>
      ) : (
        <>
      <StatsBlock gid={gid} period={period} />
      <Card title="History" className="mt-6" action={<Segmented label="Whose jobs" value={who} onChange={setWho} options={[{ value: 'all', label: 'Everyone' }, { value: 'me', label: 'Only me' }]} />}>
        <HistoryList key={`${gid}-${key}-${who}`} gid={gid} period={period} onlyMe={who === 'me'} />
      </Card>
        </>
      )}
    </>
  )
}

function StatsBlock({ gid, period }: { gid: number; period: Period }) {
  const { user } = useAuth()
  const s = useLoad(() => history.stats(gid, period), [gid, JSON.stringify(period)])
  if (s.error) return <Alert>{s.error}</Alert>
  if (!s.data) return <Loading />
  const st = s.data
  const maxShare = Math.max(st.fair_share, ...st.members.map((m) => m.share), 0.01)
  return (
    <>
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat value={`${st.completed} / ${st.due}`} label="jobs done / due" />
        <Stat value={st.on_time_rate === null ? '–' : percent(st.on_time_rate)} label={`on time · ${st.completed_late} late`} />
        <Stat value={`${st.swaps} / ${st.skips}`} label="swaps / skips" />
        <Stat value={percent(st.my_share)} label={`your effort share · fair ${percent(st.fair_share)}`} />
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_20rem]">
        <Card title="Effort points by member">
          <ul className="flex flex-col gap-3">
            {st.members.map((m) => (
              <li key={m.user_id}>
                <div className="flex justify-between text-sm">
                  <span className={m.user_id === user!.user_id ? 'font-semibold' : ''}>{m.name}</span>
                  <span>{m.effort_points} points · {m.completed} jobs · {percent(m.share)}</span>
                </div>
                <div className="relative mt-1 h-3 rounded bg-gray-100" aria-hidden="true">
                  <div className="h-3 rounded bg-brand" style={{ width: `${(m.share / maxShare) * 100}%` }} />
                  <div className="absolute -top-1 h-5 w-0.5 bg-ink" style={{ left: `${(st.fair_share / maxShare) * 100}%` }} />
                </div>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-sm text-muted">The black line is the fair share ({percent(st.fair_share)}).</p>
        </Card>
        <Card title="Your jobs by category">
          {Object.keys(st.my_categories).length === 0 ? <Empty>No completed jobs in this period.</Empty> : (
            <table className="w-full">
              <tbody>
                {Object.entries(st.my_categories).sort((a, b) => b[1] - a[1]).map(([c, n]) => (
                  <tr key={c} className="border-t border-line"><td className="py-1.5">{c}</td><td className="text-right">{n}</td></tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>
      </div>
    </>
  )
}

function HistoryList({ gid, period, onlyMe }: { gid: number; period: Period; onlyMe: boolean }) {
  const [items, setItems] = useState<HistoryItem[]>([])
  const [next, setNext] = useState<number | null>(0)
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState(false)

  const more = async () => {
    if (next === null) return
    setBusy(true)
    try {
      const p = await history.list(gid, period, { only_me: onlyMe, offset: next })
      setItems((x) => [...x, ...p.items])
      setNext(p.next_offset)
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }
  useEffect(() => {
    let live = true
    history.list(gid, period, { only_me: onlyMe, offset: 0 }).then(
      (p) => {
        if (!live) return
        setItems(p.items)
        setNext(p.next_offset)
        setBusy(false)
      },
      () => live && setError(true),
    )
    return () => {
      live = false
    }
    // The parent remounts this list (key) when the period changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gid, onlyMe])

  if (error) return <Alert>The history could not be loaded.</Alert>
  return (
    <>
      {items.length === 0 && !busy && <Empty>Nothing was completed or skipped in this period.</Empty>}
      <ul>
        {items.map((h) => (
          <li key={h.history_id} className="flex flex-wrap items-center justify-between gap-3 border-t border-line py-2">
            <div>
              <div className="font-semibold">{h.title}</div>
              <div className="text-sm text-muted">{h.member?.first_name ?? 'Former member'} · {dateTime(utcDate(h.recorded_at))}{h.category && ` · ${h.category}`}</div>
            </div>
            <div className="flex flex-wrap gap-2">
              {h.outcome === 'skipped' ? <Badge tone="amber">skipped</Badge> : h.is_late ? <Badge tone="red">{lateLabel(h.days_late)}</Badge> : <Badge tone="green">on time</Badge>}
              {h.swapped_from && <Badge tone="blue">swapped from {h.swapped_from.first_name}</Badge>}
              <Badge>Effort {h.effort_rating}/5</Badge>
            </div>
          </li>
        ))}
      </ul>
      {next !== null && items.length > 0 && <div className="mt-3"><Button onClick={more} disabled={busy}>{busy ? 'Loading…' : 'Load more'}</Button></div>}
    </>
  )
}
