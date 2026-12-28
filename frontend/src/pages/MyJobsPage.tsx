import { useState } from 'react'
import { Link } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { ai, instances, requests } from '../api/endpoints'
import type { Instance, SwapRequest } from '../api/types'
import InstanceRow from '../components/InstanceRow'
import JobForm from '../components/JobForm'
import QuickAdd from '../components/QuickAdd'
import { Alert, Badge, Button, Card, Empty, Loading, PageHeader, Segmented, Select, Stat } from '../components/ui'
import { groupTone } from '../lib/style'
import { useAppData } from '../features/AppData'
import { dateTime, localDate, longDate, percent, time } from '../lib/dates'
import { useLoad } from '../lib/useLoad'

type Kind = 'all' | 'recurring' | 'one-time'

export default function MyJobsPage() {
  const { groups, refresh: refreshNav } = useAppData()
  const [groupId, setGroupId] = useState<number | undefined>()
  const [kind, setKind] = useState<Kind>('all')
  const [newJob, setNewJob] = useState(false)
  const mj = useLoad(() => instances.myJobs(groupId), [groupId])
  const reqs = useLoad(() => requests.list(), [])
  const sums = useLoad(() => ai.summaries(), [])
  const now = new Date()

  const reloadAll = () => {
    void mj.reload()
    void reqs.reload()
    void refreshNav()
  }

  const filter = (items: Instance[]) => items.filter((i) => kind === 'all' || i.job_type === kind)

  if (groups.length === 0 && !mj.loading) {
    return (
      <>
        <PageHeader title="My jobs" subtitle={`${longDate(now)}, ${time(now)}`} />
        <Card title="Welcome to TaskRota">
          <p className="mb-4">Create a group for the people you share jobs with, or join one with an invite code.</p>
          <div className="flex gap-2">
            <Link to="/groups/new" className="rounded-lg bg-brand px-4 py-2 font-semibold text-white">Create a group</Link>
            <Link to="/groups/join" className="rounded-lg border border-line bg-white px-4 py-2">Join a group</Link>
          </div>
        </Card>
      </>
    )
  }

  const d = mj.data
  return (
    <>
      <PageHeader
        title="My jobs"
        subtitle={`${longDate(now)}, ${time(now)}`}
        actions={<Button variant="primary" onClick={() => setNewJob(true)}>New job</Button>}
      />
      {mj.error && <Alert>{mj.error}</Alert>}
      {d && (
        <div className="mb-6 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat value={d.due_today} label="due today" />
          <Stat value={d.due_this_week} label="due this week" />
          <Stat value={d.overdue} label="overdue" alert={d.overdue > 0} />
          <Stat value={d.done_this_month} label="done this month" />
        </div>
      )}
      <div className="mb-6"><QuickAdd onSaved={reloadAll} /></div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <Card>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-3">
            <Select aria-label="Filter by group" className="w-60" value={groupId ?? ''} onChange={(e) => setGroupId(e.target.value ? Number(e.target.value) : undefined)}>
              <option value="">All groups</option>
              {groups.map((g) => <option key={g.group_id} value={g.group_id}>{g.name}</option>)}
            </Select>
            <Segmented label="Job type" value={kind} onChange={setKind} options={[
              { value: 'all', label: 'All' },
              { value: 'recurring', label: 'Recurring' },
              { value: 'one-time', label: 'One-time' },
            ]} />
          </div>
          {!d ? <Loading /> : (
            <>
              <Section title="Overdue" tone="text-red-700" items={filter(d.overdue_items)} onChange={reloadAll} />
              <Section title="Today" items={filter(d.today_items.filter((i) => i.status !== 'done'))} onChange={reloadAll} todayView />
              <Section title="Later this week" items={filter(d.later_items)} onChange={reloadAll} />
              {d.overdue_items.length + d.today_items.filter((i) => i.status !== 'done').length + d.later_items.length === 0 && (
                <Empty>Nothing for you this week. 🎉</Empty>
              )}
              {/* FR-19: jobs done today stay until midnight, crossed out, so they can be undone */}
              <Section title="Done today" tone="text-muted" items={filter(d.today_items.filter((i) => i.status === 'done'))} onChange={reloadAll} />
            </>
          )}
        </Card>
        <div className="flex flex-col gap-6">
          {reqs.data?.incoming[0] && <IncomingRequest r={reqs.data.incoming[0]} more={reqs.data.incoming.length - 1} onDone={reloadAll} />}
          {sums.data?.map((s) => (
            <Card key={s.group_id} title={`Week of ${localDate(s.week_start).toLocaleDateString('en-GB', { day: 'numeric', month: 'long' })}`}>
              <div className="mb-2 flex gap-2">
                {s.ai_generated && <Badge tone="purple">AI-generated</Badge>}
                <Badge tone={groupTone(s.group_id)}>{s.group_name}</Badge>
              </div>
              {s.summary_text && <p className="mb-3">{s.summary_text}</p>}
              <table className="w-full">
                <tbody>
                  {s.metrics.members.map((m) => (
                    <tr key={m.user_id} className="border-t border-line">
                      <td className="py-1.5">{m.name}</td>
                      <td className="text-right">{percent(m.share)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-2 text-sm text-muted">Fair share: {percent(s.metrics.fair_share)}</p>
            </Card>
          ))}
          {d && (
            <Card title="Open jobs">
              {d.open_jobs === 0 ? <p className="text-muted">No open jobs in your groups.</p> : (
                <p>
                  {d.open_jobs} open {d.open_jobs === 1 ? 'job' : 'jobs'} in your groups.{' '}
                  {groups.map((g) => (
                    <Link key={g.group_id} to={`/groups/${g.group_id}#open-jobs`} className="mr-2 text-brand underline">{g.name}</Link>
                  ))}
                </p>
              )}
            </Card>
          )}
        </div>
      </div>
      {newJob && <JobForm onClose={() => setNewJob(false)} onSaved={() => { setNewJob(false); reloadAll() }} />}
    </>
  )
}

function Section({ title, items, onChange, tone, todayView }: { title: string; items: Instance[]; onChange: () => void; tone?: string; todayView?: boolean }) {
  if (items.length === 0) return null
  return (
    <div className="mt-4">
      <h3 className={`mb-1 text-lg font-semibold ${tone ?? ''}`}>{title}</h3>
      <ul>{items.map((i) => <InstanceRow key={`${i.instance_id}-${i.status}`} inst={i} onChange={onChange} todayView={todayView} />)}</ul>
    </div>
  )
}

function IncomingRequest({ r, more, onDone }: { r: SwapRequest; more: number; onDone: () => void }) {
  const [error, setError] = useState<string | null>(null)
  const act = async (fn: () => Promise<unknown>) => {
    try {
      await fn()
      onDone()
    } catch (e) {
      setError(errorMessage(e))
    }
  }
  return (
    <Card title={r.type === 'skip' ? 'Skip request' : 'Swap request'}>
      <p>
        {r.requester.first_name} asks you to {r.type === 'skip' ? 'approve skipping' : 'take'}{' '}
        <strong>{r.instance.title}</strong> ({dateTime(localDate(r.instance.due_local))}).
      </p>
      {r.share_now !== null && r.share_after !== null && (
        <p className="mt-1 text-sm text-muted">Your effort share this month: {percent(r.share_now)} → {percent(r.share_after)}</p>
      )}
      {error && <p className="mt-2 text-sm text-red-700" role="alert">{error}</p>}
      <div className="mt-3 flex gap-2">
        <Button variant="primary" onClick={() => act(() => requests.accept(r.request_id))}>Accept</Button>
        {!r.sent_to_everyone && <Button onClick={() => act(() => requests.reject(r.request_id))}>Decline</Button>}
      </div>
      {more > 0 && <Link to="/requests" className="mt-3 block text-brand underline">{more} more waiting</Link>}
    </Card>
  )
}
