import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage } from '../api/client'
import { ai, groups as groupsApi, jobs } from '../api/endpoints'
import type { AIDraft, Group, Instance, Job, JobType, Frequency } from '../api/types'
import { isoDate, localDate, time } from '../lib/dates'
import { useAppData } from '../features/AppData'
import { Alert, Badge, Button, Field, Input, Modal, Select } from './ui'

export interface JobFormProps {
  groupId?: number // fixed group (group page); otherwise the user picks one
  draft?: AIDraft | null // AI draft to start from (FR-37)
  fallbackText?: string | null // the user's text when AI failed (FR-39)
  notice?: string | null
  job?: Job // edit an existing job
  instance?: Instance // for editing a one-time job's due date and assignee
  onClose: () => void
  onSaved: () => void
}

const tomorrow = () => {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  return isoDate(d)
}

export default function JobForm({ groupId, draft, fallbackText, notice, job, instance, onClose, onSaved }: JobFormProps) {
  const { groups } = useAppData()
  const editing = !!job
  const [gid, setGid] = useState<number | undefined>(groupId ?? job?.group_id ?? groups[0]?.group_id)
  const [group, setGroup] = useState<Group | null>(null)
  const [categories, setCategories] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [suggested, setSuggested] = useState(false)
  const instDue = instance ? localDate(instance.due_local) : null

  const [f, setF] = useState({
    title: job?.title ?? draft?.title ?? '',
    description: job?.description ?? draft?.description ?? fallbackText ?? '',
    category: job?.category ?? draft?.category ?? '',
    effort_rating: job?.effort_rating ?? draft?.effort_rating ?? 2,
    job_type: (job?.job_type ?? draft?.job_type ?? 'one-time') as JobType,
    due_date: instDue ? isoDate(instDue) : draft?.due_date ?? tomorrow(),
    due_time: instDue ? time(instDue) : job?.due_time?.slice(0, 5) ?? draft?.due_time?.slice(0, 5) ?? '20:00',
    assignee: instance?.assignee?.user_id ? String(instance.assignee.user_id) : '',
    frequency: (job?.frequency ?? draft?.frequency ?? 'weekly') as Frequency,
    start_date: job?.start_date ?? draft?.due_date ?? tomorrow(),
    participants: null as number[] | null, // null = everyone
  })
  const set = <K extends keyof typeof f>(k: K, v: (typeof f)[K]) => setF((x) => ({ ...x, [k]: v }))

  useEffect(() => {
    jobs.categories().then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    if (gid === undefined) return
    groupsApi.get(gid).then((g) => {
      setGroup(g)
      setF((x) => ({
        ...x,
        participants: job ? job.participants.map((p) => p.user_id) : g.members.map((m) => m.user_id),
      }))
    }).catch(() => {})
  }, [gid, job])

  // FR-38: suggest a category and effort for a new, hand-written job.
  async function suggest() {
    if (editing || draft || suggested || !gid || f.title.trim().length < 3) return
    setSuggested(true)
    try {
      const s = await ai.suggest(gid, f.title, f.description)
      if (s.from_ai) {
        setF((x) => ({ ...x, category: x.category || s.category || '', effort_rating: s.effort_rating }))
      }
    } catch {
      /* suggestions are optional */
    }
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!gid) return
    setBusy(true)
    setError(null)
    try {
      if (editing) {
        const body: Record<string, unknown> = {
          title: f.title,
          description: f.description || null,
          effort_rating: f.effort_rating,
        }
        if (f.category) body.category = f.category
        else body.clear_category = true
        if (job!.job_type === 'recurring') {
          body.due_time = f.due_time
          body.participant_ids = f.participants
        } else if (instance) {
          body.due_at = `${f.due_date}T${f.due_time}:00`
          if (f.assignee) body.assignee_id = Number(f.assignee)
          else body.unassign = true
        }
        await jobs.update(job!.job_id, body)
      } else {
        await jobs.create(gid, {
          title: f.title,
          description: f.description || null,
          category: f.category || null,
          effort_rating: f.effort_rating,
          job_type: f.job_type,
          ...(f.job_type === 'one-time'
            ? { due_at: `${f.due_date}T${f.due_time}:00`, assignee_id: f.assignee ? Number(f.assignee) : null }
            : {
                frequency: f.frequency,
                start_date: f.start_date,
                due_time: f.due_time,
                participant_ids: f.participants,
              }),
        })
      }
      onSaved()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!job || !window.confirm(`Delete "${job.title}"? Completed turns stay in the history.`)) return
    try {
      await jobs.remove(job.job_id)
      onSaved()
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  const members = group?.members ?? []
  const toggle = (id: number) =>
    set('participants', (f.participants ?? []).includes(id) ? (f.participants ?? []).filter((x) => x !== id) : [...(f.participants ?? []), id])

  return (
    <Modal title={editing ? 'Edit job' : 'New job'} onClose={onClose}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        {draft && (
          <Alert tone="amber">
            <Badge tone="purple">AI draft</Badge> Check the details. Nothing is saved until you press “Save job”.
          </Alert>
        )}
        {notice && <Alert tone="amber">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        {!groupId && !editing && (
          <Field label="Group">
            {(id) => (
              <Select id={id} value={gid ?? ''} onChange={(e) => setGid(Number(e.target.value))}>
                {groups.map((g) => <option key={g.group_id} value={g.group_id}>{g.name}</option>)}
              </Select>
            )}
          </Field>
        )}
        <Field label="Title">{(id) => <Input id={id} required maxLength={120} value={f.title} onChange={(e) => set('title', e.target.value)} onBlur={suggest} />}</Field>
        <Field label="Description (optional)">
          {(id) => <textarea id={id} rows={2} maxLength={2000} className="w-full rounded-lg border border-line px-3 py-2" value={f.description} onChange={(e) => set('description', e.target.value)} />}
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Category">
            {(id) => (
              <Select id={id} value={f.category} onChange={(e) => set('category', e.target.value)}>
                <option value="">No category</option>
                {categories.map((c) => <option key={c}>{c}</option>)}
              </Select>
            )}
          </Field>
          <Field label="Effort" hint="1 = a few minutes, 5 = hours of work">
            {(id) => (
              <Select id={id} value={f.effort_rating} onChange={(e) => set('effort_rating', Number(e.target.value))}>
                {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} / 5</option>)}
              </Select>
            )}
          </Field>
        </div>
        {!editing && (
          <fieldset className="flex gap-6">
            <legend className="mb-1 font-medium">Type</legend>
            {(['one-time', 'recurring'] as const).map((t) => (
              <label key={t} className="flex items-center gap-2">
                <input type="radio" name="job_type" className="accent-brand" checked={f.job_type === t} onChange={() => set('job_type', t)} />
                {t === 'one-time' ? 'One-time' : 'Recurring'}
              </label>
            ))}
          </fieldset>
        )}
        {f.job_type === 'one-time' ? (
          (!editing || instance) && (
            <>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <Field label="Due date">{(id) => <Input id={id} type="date" required value={f.due_date} onChange={(e) => set('due_date', e.target.value)} />}</Field>
                <Field label="Due time">{(id) => <Input id={id} type="time" required value={f.due_time} onChange={(e) => set('due_time', e.target.value)} />}</Field>
              </div>
              <Field label="Assign to">
                {(id) => (
                  <Select id={id} value={f.assignee} onChange={(e) => set('assignee', e.target.value)}>
                    <option value="">Nobody yet (open job)</option>
                    {members.map((m) => <option key={m.user_id} value={m.user_id}>{m.first_name} {m.last_name}</option>)}
                  </Select>
                )}
              </Field>
            </>
          )
        ) : (
          <>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              {!editing && (
                <Field label="Repeats">
                  {(id) => (
                    <Select id={id} value={f.frequency} onChange={(e) => set('frequency', e.target.value as Frequency)}>
                      <option value="daily">Daily</option>
                      <option value="weekly">Weekly</option>
                      <option value="monthly">Monthly</option>
                    </Select>
                  )}
                </Field>
              )}
              {!editing && <Field label="First time on">{(id) => <Input id={id} type="date" required value={f.start_date} onChange={(e) => set('start_date', e.target.value)} />}</Field>}
              <Field label="Due time">{(id) => <Input id={id} type="time" required value={f.due_time} onChange={(e) => set('due_time', e.target.value)} />}</Field>
            </div>
            <fieldset>
              <legend className="mb-1 font-medium">Takes turns</legend>
              <div className="flex flex-wrap gap-x-5 gap-y-1">
                {members.map((m) => (
                  <label key={m.user_id} className="flex items-center gap-2">
                    <input type="checkbox" className="accent-brand" checked={(f.participants ?? []).includes(m.user_id)} onChange={() => toggle(m.user_id)} />
                    {m.first_name}
                  </label>
                ))}
              </div>
              <p className="mt-1 text-sm text-muted">When everyone is ticked, new members join the rotation too.</p>
            </fieldset>
            {editing && <p className="text-sm text-muted">Changes apply to turns that are not done yet.</p>}
          </>
        )}
        <div className="flex flex-wrap justify-between gap-2 pt-2">
          <div>{editing && <Button variant="danger" onClick={remove}>Delete job</Button>}</div>
          <div className="flex gap-2">
            <Button onClick={onClose}>Cancel</Button>
            <Button type="submit" variant="primary" disabled={busy || !gid || (f.job_type === 'recurring' && (f.participants ?? []).length === 0)}>
              {busy ? 'Saving…' : 'Save job'}
            </Button>
          </div>
        </div>
      </form>
    </Modal>
  )
}
