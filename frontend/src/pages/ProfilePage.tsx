import { useState } from 'react'
import type { FormEvent } from 'react'
import { errorMessage, tokenStore } from '../api/client'
import { auth } from '../api/endpoints'
import CodeField from '../components/CodeField'
import { Alert, Button, Card, Field, Input, PageHeader } from '../components/ui'
import { useAuth } from '../features/auth/AuthContext'

export default function ProfilePage() {
  const { user, setUser, logout } = useAuth()
  const [f, setF] = useState({
    first_name: user!.first_name,
    last_name: user!.last_name,
    email: user!.email,
    reminder_emails: user!.reminder_emails,
    digest_emails: user!.digest_emails,
  })
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [pw, setPw] = useState({ current: '', next: '', code: '' })
  const [del, setDel] = useState({ password: '', code: '' })
  const [delMsg, setDelMsg] = useState<string | null>(null)
  const [pwMsg, setPwMsg] = useState<{ ok: boolean; text: string } | null>(null)

  async function save(e: FormEvent) {
    e.preventDefault()
    try {
      setUser(await auth.updateMe(f))
      setMsg({ ok: true, text: 'Profile saved.' })
    } catch (err) {
      setMsg({ ok: false, text: errorMessage(err) })
    }
  }

  async function changePw(e: FormEvent) {
    e.preventDefault()
    try {
      const { access_token } = await auth.changePassword(pw.current, pw.next, pw.code)
      tokenStore.set(access_token) // this session stays logged in; all others are logged out
      setPw({ current: '', next: '', code: '' })
      setPwMsg({ ok: true, text: 'Password changed. You were logged out on your other devices.' })
    } catch (err) {
      setPwMsg({ ok: false, text: errorMessage(err) })
    }
  }

  async function deleteAccount(e: FormEvent) {
    e.preventDefault()
    if (!window.confirm('Delete your account? This cannot be undone.')) return
    try {
      await auth.deleteAccount(del.password, del.code)
      logout('Your account has been deleted.')
    } catch (err) {
      setDelMsg(errorMessage(err))
    }
  }

  return (
    <>
      <PageHeader title="Profile" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Your details">
          <form onSubmit={save} className="flex flex-col gap-4">
            {msg && <Alert tone={msg.ok ? 'green' : 'red'}>{msg.text}</Alert>}
            <Field label="First name">{(id) => <Input id={id} required value={f.first_name} onChange={(e) => setF({ ...f, first_name: e.target.value })} />}</Field>
            <Field label="Last name">{(id) => <Input id={id} required value={f.last_name} onChange={(e) => setF({ ...f, last_name: e.target.value })} />}</Field>
            <Field label="E-mail">{(id) => <Input id={id} type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />}</Field>
            <fieldset className="flex flex-col gap-2">
              <legend className="mb-1 font-medium">E-mails</legend>
              <label className="flex items-center gap-2">
                <input type="checkbox" className="size-4 accent-brand" checked={f.reminder_emails} onChange={(e) => setF({ ...f, reminder_emails: e.target.checked })} />
                Reminders before a job is due and when it is overdue
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" className="size-4 accent-brand" checked={f.digest_emails} onChange={(e) => setF({ ...f, digest_emails: e.target.checked })} />
                Weekly summary e-mail (if the group sends one)
              </label>
            </fieldset>
            <div><Button type="submit" variant="primary">Save</Button></div>
          </form>
        </Card>
        <Card title="Change password">
          <form onSubmit={changePw} className="flex flex-col gap-4">
            {pwMsg && <Alert tone={pwMsg.ok ? 'green' : 'red'}>{pwMsg.text}</Alert>}
            <Field label="Current password">{(id) => <Input id={id} type="password" required autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} />}</Field>
            <Field label="New password" hint="At least 8 characters.">{(id) => <Input id={id} type="password" required minLength={8} autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} />}</Field>
            <CodeField value={pw.code} onChange={(code) => setPw({ ...pw, code })} send={() => auth.sendCode('change_password')} />
            <div><Button type="submit" variant="primary">Change password</Button></div>
          </form>
        </Card>
      </div>
      <Card title="Delete account" className="mt-6 border-red-200">
        <form onSubmit={deleteAccount} className="flex max-w-lg flex-col gap-4">
          <p>
            Your name, e-mail address and settings are deleted. Your future turns go to other members, and your past
            turns stay in each group's history as “Former member”. Groups where you are the only member are deleted.
            If you own a group with other members, make someone else the owner first.
          </p>
          {delMsg && <Alert>{delMsg}</Alert>}
          <Field label="Password">{(id) => <Input id={id} type="password" required autoComplete="current-password" value={del.password} onChange={(e) => setDel({ ...del, password: e.target.value })} />}</Field>
          <CodeField value={del.code} onChange={(code) => setDel({ ...del, code })} send={() => auth.sendCode('delete_account')} />
          <div><Button type="submit" variant="danger">Delete my account</Button></div>
        </form>
      </Card>
    </>
  )
}
