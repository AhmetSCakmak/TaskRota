import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { groups } from '../api/endpoints'
import { Alert, Button, Card, Field, Input, PageHeader } from '../components/ui'
import { useAppData } from '../features/AppData'

export function CreateGroupPage() {
  const nav = useNavigate()
  const { refresh } = useAppData()
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    try {
      const g = await groups.create(name)
      await refresh()
      nav(`/groups/${g.group_id}`)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <>
      <PageHeader title="Create a group" subtitle="A flat, a club, a project team: anyone who shares jobs." />
      <Card className="max-w-lg">
        <form onSubmit={submit} className="flex flex-col gap-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Group name">{(id) => <Input id={id} required maxLength={100} placeholder="e.g. Kadıköy Flat" value={name} onChange={(e) => setName(e.target.value)} />}</Field>
          <div><Button type="submit" variant="primary">Create group</Button></div>
        </form>
      </Card>
    </>
  )
}

export function JoinGroupPage() {
  const nav = useNavigate()
  const { code: codeParam } = useParams()
  const { refresh } = useAppData()
  const [code, setCode] = useState(codeParam ?? '')
  const [error, setError] = useState<string | null>(null)

  async function submit(e?: FormEvent) {
    e?.preventDefault()
    try {
      const g = await groups.join(code)
      await refresh()
      nav(`/groups/${g.group_id}`)
    } catch (err) {
      setError(errorMessage(err))
    }
  }

  return (
    <>
      <PageHeader title="Join a group" subtitle="Ask a member for the group's invite code or link." />
      <Card className="max-w-lg">
        <form onSubmit={submit} className="flex flex-col gap-4">
          {error && <Alert>{error}</Alert>}
          <Field label="Invite code">{(id) => <Input id={id} required className="font-mono uppercase tracking-widest" value={code} onChange={(e) => setCode(e.target.value)} />}</Field>
          <div><Button type="submit" variant="primary">Join group</Button></div>
        </form>
      </Card>
    </>
  )
}

/** The single-use link from an invitation e-mail (FR-52). */
export function AcceptInvitePage() {
  const { token } = useParams()
  const nav = useNavigate()
  const { refresh } = useAppData()
  const [error, setError] = useState<string | null>(null)
  const started = useRef(false)

  useEffect(() => {
    if (started.current || !token) return
    started.current = true
    groups
      .acceptInvitation(token)
      .then(async (g) => {
        await refresh()
        nav(`/groups/${g.group_id}`, { replace: true })
      })
      .catch((err) => setError(errorMessage(err)))
  }, [token, nav, refresh])

  return (
    <>
      <PageHeader title="Invitation" />
      {error ? <Alert>{error}</Alert> : <p className="text-muted">Joining the group…</p>}
    </>
  )
}
