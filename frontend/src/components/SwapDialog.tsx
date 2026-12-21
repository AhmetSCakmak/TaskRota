import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage } from '../api/client'
import { groups, instances, requests } from '../api/endpoints'
import type { Instance, Member } from '../api/types'
import { dateTime, localDate } from '../lib/dates'
import { useAuth } from '../features/auth/AuthContext'
import { Alert, Button, Field, Modal, Select } from './ui'

/** Send a swap or skip request for one of the user's turns (FR-26, FR-27). */
export default function SwapDialog({ instance, onClose, onSent }: { instance: Instance; onClose: () => void; onSent: () => void }) {
  const { user } = useAuth()
  const [kind, setKind] = useState<'swap' | 'skip'>('swap')
  const [members, setMembers] = useState<Member[]>([])
  const [isOwner, setIsOwner] = useState(false)
  const [theirs, setTheirs] = useState<Instance[]>([])
  const [target, setTarget] = useState('') // '' = everyone
  const [ret, setRet] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    groups.get(instance.group_id).then((g) => {
      setMembers(g.members.filter((m) => m.user_id !== user?.user_id))
      setIsOwner(g.role === 'owner')
    }).catch(() => {})
    instances.ofGroup(instance.group_id).then(setTheirs).catch(() => {})
  }, [instance.group_id, user])

  const targetJobs = theirs.filter((i) => target && i.assignee?.user_id === Number(target) && i.status !== 'done')

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await requests.create({
        instance_id: instance.instance_id,
        type: kind,
        target_id: kind === 'swap' && target ? Number(target) : null,
        return_instance_id: kind === 'swap' && target && ret ? Number(ret) : null,
        message: message || null,
      })
      onSent()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal title={`Swap or skip: ${instance.title}`} onClose={onClose}>
      <form onSubmit={submit} className="flex flex-col gap-4">
        <p className="text-muted">{instance.group_name} · due {dateTime(localDate(instance.due_local))}</p>
        {error && <Alert>{error}</Alert>}
        {instance.job_type === 'recurring' && (
          <fieldset className="flex gap-6">
            <legend className="mb-1 font-medium">Request</legend>
            <label className="flex items-center gap-2"><input type="radio" className="accent-brand" checked={kind === 'swap'} onChange={() => setKind('swap')} /> Swap with someone</label>
            <label className="flex items-center gap-2"><input type="radio" className="accent-brand" checked={kind === 'skip'} onChange={() => setKind('skip')} /> Skip my turn</label>
          </fieldset>
        )}
        {kind === 'swap' ? (
          <>
            <Field label="Ask">
              {(id) => (
                <Select id={id} value={target} onChange={(e) => { setTarget(e.target.value); setRet('') }}>
                  <option value="">Everyone in the group (first to accept)</option>
                  {members.map((m) => <option key={m.user_id} value={m.user_id}>{m.first_name} {m.last_name}</option>)}
                </Select>
              )}
            </Field>
            {target && (
              <Field label="Job you take in return">
                {(id) => (
                  <Select id={id} value={ret} onChange={(e) => setRet(e.target.value)}>
                    <option value="">Let them choose (or none)</option>
                    {targetJobs.map((i) => <option key={i.instance_id} value={i.instance_id}>{i.title} · {dateTime(localDate(i.due_local))}</option>)}
                  </Select>
                )}
              </Field>
            )}
          </>
        ) : (
          <p className="text-muted">
            {isOwner
              ? 'You are the group owner, so this is approved at once. The next person in the rotation takes this turn, and the history shows it as skipped.'
              : 'The group owner decides. If approved, the next person in the rotation takes this turn.'}
          </p>
        )}
        <Field label={kind === 'skip' ? 'Reason (optional)' : 'Message (optional)'}>
          {(id) => <textarea id={id} rows={2} maxLength={500} className="w-full rounded-lg border border-line px-3 py-2" value={message} onChange={(e) => setMessage(e.target.value)} />}
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Cancel</Button>
          <Button type="submit" variant="primary" disabled={busy}>{kind === 'skip' && isOwner ? 'Skip my turn' : 'Send request'}</Button>
        </div>
      </form>
    </Modal>
  )
}
