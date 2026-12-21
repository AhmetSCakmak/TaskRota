import { useState } from 'react'
import { errorMessage } from '../api/client'
import { instances, requests } from '../api/endpoints'
import type { Instance, SwapRequest } from '../api/types'
import { Alert, Badge, Button, Card, Empty, Loading, PageHeader, Select } from '../components/ui'
import { groupTone } from '../lib/style'
import SwapDialog from '../components/SwapDialog'
import { useAuth } from '../features/auth/AuthContext'
import { useAppData } from '../features/AppData'
import { addDays, dateTime, isoDate, localDate, percent, utcDate } from '../lib/dates'
import { useLoad } from '../lib/useLoad'

const statusTone = { accepted: 'green', rejected: 'red', cancelled: 'gray', expired: 'gray', pending: 'amber' } as const

/** FR-29. */
export default function SwapRequestsPage() {
  const { refresh } = useAppData()
  const lists = useLoad(() => requests.list(), [])
  // My not-done turns from two weeks back (overdue ones can be swapped too) to the end of the
  // 5-week planning horizon
  const mine = useLoad(() => {
    const today = new Date()
    return instances.myCalendar(isoDate(addDays(today, -14)), isoDate(addDays(today, 35)), false)
  }, [])
  const [error, setError] = useState<string | null>(null)
  const [newFor, setNewFor] = useState<Instance | null>(null)
  const [pick, setPick] = useState('')

  const reload = () => {
    void lists.reload()
    void mine.reload()
    void refresh()
  }
  const act = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
      reload()
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  const myOpen = (mine.data ?? []).filter((i) => i.status !== 'done' && i.can_complete)

  return (
    <>
      <PageHeader title="Swap requests" />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {!lists.data ? <Loading /> : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Waiting for you" className="lg:col-span-2">
            {lists.data.incoming.length === 0 ? <Empty>No requests are waiting for you.</Empty> : (
              <ul>{lists.data.incoming.map((r) => <Incoming key={r.request_id} r={r} act={act} />)}</ul>
            )}
          </Card>
          <Card title="Sent by you">
            {lists.data.sent.length === 0 ? <Empty>You have no pending requests.</Empty> : (
              <ul>
                {lists.data.sent.map((r) => (
                  <li key={r.request_id} className="flex items-center justify-between gap-3 border-t border-line py-3">
                    <div>
                      <div className="font-semibold">{r.type === 'skip' ? 'Skip' : 'Swap'}: {r.instance.title}</div>
                      <div className="text-sm text-muted">to {r.type === 'skip' ? 'the owner' : r.sent_to_everyone ? 'everyone' : r.target?.first_name} · {r.group_name} · sent {dateTime(utcDate(r.created_at))}</div>
                    </div>
                    <Button size="sm" onClick={() => act(() => requests.cancel(r.request_id))}>Cancel</Button>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="New request">
            {myOpen.length === 0 ? <Empty>You have no upcoming jobs to swap or skip.</Empty> : (
              <div className="flex gap-2">
                <Select aria-label="Your job" value={pick} onChange={(e) => setPick(e.target.value)}>
                  <option value="">Choose one of your jobs</option>
                  {myOpen.map((i) => <option key={i.instance_id} value={i.instance_id}>{i.title} · {dateTime(localDate(i.due_local))}</option>)}
                </Select>
                <Button variant="primary" disabled={!pick} onClick={() => setNewFor(myOpen.find((i) => i.instance_id === Number(pick)) ?? null)}>Continue</Button>
              </div>
            )}
          </Card>
          <Card title="Past requests" className="lg:col-span-2">
            {lists.data.past.length === 0 ? <Empty>No past requests.</Empty> : (
              <ul>
                {lists.data.past.map((r) => (
                  <li key={r.request_id} className="flex flex-wrap items-center justify-between gap-3 border-t border-line py-2">
                    <span>
                      {r.type === 'skip' ? 'Skip' : 'Swap'}: <strong>{r.instance.title}</strong> · {r.requester.first_name}
                      {r.target && r.type === 'swap' && ` → ${r.target.first_name}`}
                      <span className="text-sm text-muted"> · {r.group_name}</span>
                    </span>
                    <Badge tone={statusTone[r.status]}>{r.status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
      {newFor && <SwapDialog instance={newFor} onClose={() => setNewFor(null)} onSent={() => { setNewFor(null); setPick(''); reload() }} />}
    </>
  )
}

function Incoming({ r, act }: { r: SwapRequest; act: (fn: () => Promise<unknown>) => void }) {
  const { user } = useAuth()
  const myJobs = useLoad(() => (r.type === 'swap' && !r.return_instance ? instances.ofGroup(r.group_id) : Promise.resolve([])), [r.request_id])
  const [give, setGive] = useState('')
  const giveable = (myJobs.data ?? []).filter((i) => i.assignee?.user_id === user!.user_id && i.status !== 'done')
  return (
    <li className="border-t border-line py-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="mb-1 flex flex-wrap gap-2">
            <Badge tone={groupTone(r.group_id)}>{r.group_name}</Badge>
            <Badge tone={r.type === 'skip' ? 'amber' : 'blue'}>{r.type === 'skip' ? 'Skip request' : r.sent_to_everyone ? 'Swap · to everyone' : 'Swap'}</Badge>
          </div>
          <p>
            <strong>{r.requester.first_name}</strong> {r.type === 'skip' ? 'wants to skip' : 'asks you to take'} <strong>{r.instance.title}</strong> ({dateTime(localDate(r.instance.due_local))}, effort {r.instance.effort_rating}/5)
            {r.return_instance && <> and gives you <strong>{r.return_instance.title}</strong> ({dateTime(localDate(r.return_instance.due_local))})</>}.
          </p>
          {r.message && <p className="mt-1 text-muted">“{r.message}”</p>}
          <p className="mt-1 text-sm text-muted">
            Sent {dateTime(utcDate(r.created_at))}
            {r.share_now !== null && r.share_after !== null && <> · your effort share this month: {percent(r.share_now)} → {percent(r.share_after)}</>}
          </p>
          {r.type === 'swap' && !r.return_instance && giveable.length > 0 && (
            <Select aria-label="Job to give in return" className="mt-2 max-w-sm" value={give} onChange={(e) => setGive(e.target.value)}>
              <option value="">Give nothing in return</option>
              {giveable.map((i) => <option key={i.instance_id} value={i.instance_id}>Give: {i.title} · {dateTime(localDate(i.due_local))}</option>)}
            </Select>
          )}
        </div>
        <div className="flex gap-2">
          <Button variant="primary" onClick={() => act(() => requests.accept(r.request_id, give ? Number(give) : null))}>Accept</Button>
          {!r.sent_to_everyone && <Button onClick={() => act(() => requests.reject(r.request_id))}>Decline</Button>}
        </div>
      </div>
    </li>
  )
}
