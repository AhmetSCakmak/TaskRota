import { useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { auth } from '../api/endpoints'
import { Alert, Button, Field, Input } from '../components/ui'
import { useAuth } from '../features/auth/AuthContext'

function AuthShell({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-start justify-center p-4 pt-[10vh]">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center text-3xl font-bold text-brand">TaskRota</div>
        <div className="rounded-xl border border-line bg-white p-6">
          <h1 className="mb-4 text-2xl font-bold">{title}</h1>
          {children}
        </div>
      </div>
    </div>
  )
}

function useNext() {
  const loc = useLocation()
  return (loc.state as { from?: string } | null)?.from ?? '/'
}

function useNotice() {
  const fromLogout = useAuth().notice
  return (useLocation().state as { notice?: string } | null)?.notice ?? fromLogout
}

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const next = useNext()
  const notice = useNotice()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await login(email, password)
      navigate(next, { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title="Log in">
      <form onSubmit={submit} className="flex flex-col gap-4">
        {notice && !error && <Alert tone="green">{notice}</Alert>}
        {error && <Alert>{error}</Alert>}
        <Field label="E-mail">
          {(id) => <Input id={id} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />}
        </Field>
        <Field label="Password">
          {(id) => <Input id={id} type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />}
        </Field>
        <Button type="submit" variant="primary" disabled={busy}>{busy ? 'Logging in…' : 'Log in'}</Button>
        <Link to="/forgot-password" className="text-center text-brand hover:underline">Forgot password?</Link>
        <p className="text-center text-muted">
          No account yet? <Link to="/register" state={{ from: next }} className="text-brand hover:underline">Register</Link>
        </p>
      </form>
    </AuthShell>
  )
}

export function RegisterPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const next = useNext()
  const [f, setF] = useState({ first_name: '', last_name: '', email: '', password: '', confirm: '' })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value })

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (f.password !== f.confirm) {
      setError('The passwords do not match.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const { confirm: _confirm, ...body } = f
      void _confirm
      await auth.register(body)
      await login(f.email, f.password)
      navigate(next, { replace: true })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title="Create an account">
      <form onSubmit={submit} className="flex flex-col gap-4">
        {error && <Alert>{error}</Alert>}
        <div className="grid grid-cols-2 gap-3">
          <Field label="First name">{(id) => <Input id={id} required autoComplete="given-name" value={f.first_name} onChange={set('first_name')} />}</Field>
          <Field label="Last name">{(id) => <Input id={id} required autoComplete="family-name" value={f.last_name} onChange={set('last_name')} />}</Field>
        </div>
        <Field label="E-mail">{(id) => <Input id={id} type="email" required autoComplete="email" value={f.email} onChange={set('email')} />}</Field>
        <Field label="Password" hint="At least 8 characters.">
          {(id) => <Input id={id} type="password" required minLength={8} autoComplete="new-password" value={f.password} onChange={set('password')} />}
        </Field>
        <Field label="Repeat password">
          {(id) => <Input id={id} type="password" required autoComplete="new-password" value={f.confirm} onChange={set('confirm')} />}
        </Field>
        <Button type="submit" variant="primary" disabled={busy}>{busy ? 'Creating account…' : 'Create account'}</Button>
        <p className="text-center text-muted">
          Already registered? <Link to="/login" state={{ from: next }} className="text-brand hover:underline">Log in</Link>
        </p>
      </form>
    </AuthShell>
  )
}
