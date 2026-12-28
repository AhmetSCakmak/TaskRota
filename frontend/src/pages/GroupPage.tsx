import { useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { groups, instances, jobs } from '../api/endpoints'
import type { Group, Instance, Job } from '../api/types'
import Calendar from '../components/Calendar'
import JobForm from '../components/JobForm'
import QuickAdd from '../components/QuickAdd'
import SuggestJobs from '../components/SuggestJobs'
import { Alert, Badge, Button, Card, Empty, Field, Input, Loading, Modal, PageHeader, Select } from '../components/ui'
import { useAuth } from '../features/auth/AuthContext'
import { useAppData } from '../features/AppData'
import { addDays, dateTime, localDate, percent, startOfWeek, utcDate } from '../lib/dates'
import { useLoad } from '../lib/useLoad'

export default function GroupPage() {
  const id = Number(useParams().id)
  const { user } = useAuth()
  const { refresh: refreshNav } = useAppData()
  const nav = useNavigate()
  const g = useLoad(() => groups.get(id), [id])
  const open = useLoad(() => instances.open(id), [id])
  const jobList = useLoad(() => jobs.list(id), [id])
  const [tick, setTick] = useState(0)
  const [newJob, setNewJob] = useState(false)
  const [editJob, setEditJob] = useState<Job | null>(null)
  const [settings, setSettings] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const reload = () => {
    void g.reload()
    void open.reload()
    void jobList.reload()
    void refreshNav()
    setTick((t) => t + 1)
  }

  const act = async (fn: () => Promise<unknown>, after?: () => void) => {
    setError(null)
    try {
      await fn()
      if (after) after()
      else reload()
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  if (g.error) return <Alert>{g.error}</Alert>
  if (!g.data) return <Loading />
  const group = g.data
  const owner = group.role === 'owner'
  const week = startOfWeek(new Date())
  const isNew = group.members.length === 1 && (jobList.data?.length ?? 0) === 0

  const leaveOrDelete = () => {
    if (owner && group.members.length === 1) {
      if (window.confirm(`Delete "${group.name}" with all its jobs and history? This cannot be undone.`))
        void act(() => groups.remove(id), () => { void refreshNav(); nav('/') })
    } else if (window.confirm(`Leave "${group.name}"? Your future turns go to other members.`)) {
      void act(() => groups.leave(id), () => { void refreshNav(); nav('/') })
    }
  }

  return (
    <>
      <PageHeader
        title={group.name}
        subtitle={`You are ${owner ? 'the owner' : 'a member'} · ${group.members.length} members · ${group.recurring_job_count} recurring jobs · current week ${week.getDate()}–${addDays(week, 6).toLocaleDateString('en-GB', { day: 'numeric', month: 'long' })}`}
        actions={
          <>
            <Button variant="primary" onClick={() => setNewJob(true)}>New job</Button>
            {owner && <Button onClick={() => setSettings(true)}>Group settings</Button>}
          </>
        }
      />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {isNew && <SetupChecklist group={group} />}
      {group.ai_enabled && <div className="mb-6"><QuickAdd groupId={id} onSaved={reload} /></div>}
      <Card className="mb-6">
        <Calendar mode="group" viewerId={user!.user_id} load={(f, t) => instances.ofGroup(id, f, t)} reloadKey={`${id}-${tick}`} />
      </Card>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="flex flex-col gap-6">
          <Card title="Open jobs">
            <div id="open-jobs" />
            {!open.data?.length ? <Empty>No open jobs.</Empty> : (
              <ul>{open.data.map((i) => <OpenJob key={i.instance_id} inst={i} onClaim={() => act(() => instances.claim(i.instance_id))} />)}</ul>
            )}
          </Card>
          <Card title="Jobs">
            {!jobList.data?.length ? <Empty>No jobs yet. Add the first one with “New job”.</Empty> : (
              <ul>
                {jobList.data.map((j) => (
                  <li key={j.job_id} className="flex items-center justify-between gap-3 border-t border-line py-2">
                    <div>
                      <div className="font-semibold">{j.title}</div>
                      <div className="text-sm text-muted">
                        {j.job_type === 'recurring' ? `${j.frequency} at ${j.due_time?.slice(0, 5)} · ${j.participants.map((p) => p.first_name).join(', ')}` : 'one-time'}
                        {j.category && ` · ${j.category}`} · effort {j.effort_rating}/5
                      </div>
                    </div>
                    {(owner || j.created_by === user!.user_id) && <Button size="sm" onClick={() => setEditJob(j)}>Edit</Button>}
                  </li>
                ))}
              </ul>
            )}
            {group.ai_enabled && !!jobList.data?.length && <SuggestJobs key={id} groupId={id} onSaved={reload} />}
          </Card>
        </div>
        <div className="flex flex-col gap-6">
          <Card title={`Members and effort share in ${new Date().toLocaleDateString('en-GB', { month: 'long' })}`}>
            <table className="w-full">
              <tbody>
                {group.members.map((m) => (
                  <tr key={m.user_id} className="border-t border-line">
                    <td className="py-2">{m.first_name} {m.last_name}{m.user_id === user!.user_id && ' (you)'}</td>
                    <td className="text-muted">{m.role}</td>
                    <td className="text-right">{percent(m.effort_share)}</td>
                    <td className="w-24 text-right">
                      {owner && m.user_id !== user!.user_id && (
                        <Button size="sm" variant="danger" onClick={() => window.confirm(`Remove ${m.first_name} from the group?`) && act(() => groups.removeMember(id, m.user_id))}>
                          Remove
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <InvitePanel group={group} />
          <div>
            <Button variant="danger" onClick={leaveOrDelete}>{owner && group.members.length === 1 ? 'Delete group' : 'Leave group'}</Button>
            {owner && group.members.length > 1 && <p className="mt-1 text-sm text-muted">To leave, first make another member the owner in Group settings.</p>}
          </div>
        </div>
      </div>
      {newJob && <JobForm groupId={id} onClose={() => setNewJob(false)} onSaved={() => { setNewJob(false); reload() }} />}
      {editJob && <EditJob job={editJob} onClose={() => setEditJob(null)} onSaved={() => { setEditJob(null); reload() }} />}
      {settings && <SettingsDialog group={group} onClose={() => setSettings(false)} onChanged={reload} onDeleted={() => { void refreshNav(); nav('/') }} />}
    </>
  )
}

function OpenJob({ inst, onClaim }: { inst: Instance; onClaim: () => void }) {
  return (
    <li className="flex items-center justify-between gap-3 border-t border-line py-3">
      <div>
        <div className="font-semibold">{inst.title}</div>
        <div className="text-sm text-muted">
          {inst.job_type === 'recurring' ? inst.frequency : 'One-time'}{inst.category && ` · ${inst.category}`} · due {dateTime(localDate(inst.due_local))}
          {inst.is_overdue && <> · <span className="text-red-700">overdue</span></>}
        </div>
      </div>
      <div className="flex items-center gap-2">
        <Badge>Effort {inst.effort_rating}/5</Badge>
        <Button variant="primary" size="sm" onClick={onClaim}>Claim</Button>
      </div>
    </li>
  )
}

/** One-time jobs are edited together with their single turn (due date, assignee). */
function EditJob({ job, onClose, onSaved }: { job: Job; onClose: () => void; onSaved: () => void }) {
  const inst = useLoad(() => (job.job_type === 'one-time' ? instances.ofGroup(job.group_id) : Promise.resolve([])), [job.job_id])
  if (inst.loading) return null
  const mine = inst.data?.find((i) => i.job_id === job.job_id && i.status !== 'done')
  return <JobForm job={job} instance={mine} onClose={onClose} onSaved={onSaved} />
}

function SetupChecklist({ group }: { group: Group }) {
  return (
    <Card title="Set up your group" className="mb-6">
      <ol className="list-inside list-decimal space-y-1">
        <li className="text-muted line-through">Create the group</li>
        <li>Invite members with the code <strong className="font-mono">{group.invite_code}</strong> or by e-mail (below)</li>
        <li>Add your first job with “New job” or AI quick-add</li>
      </ol>
    </Card>
  )
}

function InvitePanel({ group }: { group: Group }) {
  const { user } = useAuth()
  const inv = useLoad(() => groups.invitations(group.group_id), [group.group_id])
  const [email, setEmail] = useState('')
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const link = `${window.location.origin}/join/${group.invite_code}`

  async function send(e: FormEvent) {
    e.preventDefault()
    try {
      await groups.invite(group.group_id, email)
      setMsg({ ok: true, text: `Invitation sent to ${email}.` })
      setEmail('')
      void inv.reload()
    } catch (err) {
      setMsg({ ok: false, text: errorMessage(err) })
    }
  }

  const copy = (text: string, what: string) =>
    navigator.clipboard.writeText(text).then(
      () => setMsg({ ok: true, text: `${what} copied.` }),
      () => setMsg({ ok: false, text: `Copy failed. ${what}: ${text}` }),
    )

  return (
    <Card title="Invite members">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span>Invite code</span>
        <code className="rounded bg-gray-100 px-2 py-1 font-mono text-lg tracking-widest">{group.invite_code}</code>
        <Button size="sm" onClick={() => copy(group.invite_code, 'Code')}>Copy code</Button>
        <Button size="sm" onClick={() => copy(link, 'Link')}>Copy link</Button>
      </div>
      <form onSubmit={send} className="flex gap-2">
        <label htmlFor="invite-email" className="sr-only">E-mail address</label>
        <Input id="invite-email" type="email" required placeholder="name@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        <Button type="submit" variant="primary" className="shrink-0">Send invite</Button>
      </form>
      {msg && <div className="mt-3"><Alert tone={msg.ok ? 'green' : 'red'}>{msg.text}</Alert></div>}
      {!!inv.data?.length && (
        <>
          <h3 className="mt-4 mb-1 font-semibold">Pending invitations</h3>
          <ul>
            {inv.data.map((i) => (
              <li key={i.invitation_id} className="flex items-center justify-between gap-3 border-t border-line py-2">
                <span className="min-w-0 wrap-anywhere">{i.email} <span className="text-sm text-muted">· sent {utcDate(i.sent_at).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })}</span></span>
                {(group.role === 'owner' || i.invited_by === user!.user_id) && (
                  <Button size="sm" onClick={() => groups.cancelInvitation(group.group_id, i.invitation_id).then(inv.reload)}>Cancel</Button>
                )}
              </li>
            ))}
          </ul>
        </>
      )}
    </Card>
  )
}

function SettingsDialog({ group, onClose, onChanged, onDeleted }: { group: Group; onClose: () => void; onChanged: () => void; onDeleted: () => void }) {
  const { user } = useAuth()
  const [f, setF] = useState({ name: group.name, ai_enabled: group.ai_enabled, summary_email_enabled: group.summary_email_enabled })
  const [newOwner, setNewOwner] = useState('')
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const run = async (fn: () => Promise<unknown>, text: string, close = false) => {
    try {
      await fn()
      onChanged()
      if (close) onClose()
      else setMsg({ ok: true, text })
    } catch (e) {
      setMsg({ ok: false, text: errorMessage(e) })
    }
  }
  const others = group.members.filter((m) => m.user_id !== user!.user_id)

  return (
    <Modal title="Group settings" onClose={onClose}>
      <div className="flex flex-col gap-5">
        {msg && <Alert tone={msg.ok ? 'green' : 'red'}>{msg.text}</Alert>}
        <form onSubmit={(e) => { e.preventDefault(); void run(() => groups.update(group.group_id, f), 'Settings saved.') }} className="flex flex-col gap-3">
          <Field label="Group name">{(id) => <Input id={id} required value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />}</Field>
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1 size-4 accent-brand" checked={f.ai_enabled} onChange={(e) => setF({ ...f, ai_enabled: e.target.checked })} />
            <span>AI suggestions<span className="block text-sm text-muted">Quick-add, ideas for new jobs, category and effort suggestions and the weekly AI summary. When off, nothing from this group is sent to the AI provider.</span></span>
          </label>
          <label className="flex items-start gap-2">
            <input type="checkbox" className="mt-1 size-4 accent-brand" checked={f.summary_email_enabled} onChange={(e) => setF({ ...f, summary_email_enabled: e.target.checked })} />
            <span>Weekly AI summary e-mail<span className="block text-sm text-muted">Sent to members who have not turned it off in their profile.</span></span>
          </label>
          <div><Button type="submit" variant="primary">Save settings</Button></div>
        </form>
        <div className="border-t border-line pt-4">
          <h3 className="mb-2 font-semibold">Invite code</h3>
          <p className="mb-2 text-sm text-muted">A new code stops the old code and old links from working.</p>
          <Button onClick={() => run(() => groups.regenerateCode(group.group_id), 'New invite code created.')}>Regenerate invite code</Button>
        </div>
        {others.length > 0 && (
          <div className="border-t border-line pt-4">
            <h3 className="mb-2 font-semibold">Transfer ownership</h3>
            <div className="flex gap-2">
              <Select aria-label="New owner" value={newOwner} onChange={(e) => setNewOwner(e.target.value)}>
                <option value="">Choose a member</option>
                {others.map((m) => <option key={m.user_id} value={m.user_id}>{m.first_name} {m.last_name}</option>)}
              </Select>
              <Button disabled={!newOwner} onClick={() => window.confirm('You will become a regular member. Continue?') && run(() => groups.transfer(group.group_id, Number(newOwner)), '', true)}>Transfer</Button>
            </div>
          </div>
        )}
        <div className="border-t border-line pt-4">
          <h3 className="mb-2 font-semibold">Delete group</h3>
          <p className="mb-2 text-sm text-muted">Removes the group with all its jobs, requests and history for everyone.</p>
          <Button variant="danger" onClick={async () => {
            if (!window.confirm(`Delete "${group.name}" for all members? This cannot be undone.`)) return
            try { await groups.remove(group.group_id); onDeleted() } catch (e) { setMsg({ ok: false, text: errorMessage(e) }) }
          }}>Delete group</Button>
        </div>
      </div>
    </Modal>
  )
}
