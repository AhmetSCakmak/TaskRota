import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { errorMessage } from '../api/client'
import { auth } from '../api/endpoints'
import { Alert, Button, Field, Input } from '../components/ui'

/** Forgot password: a code by e-mail, then a new password. */
export default function ForgotPasswordPage() {
  const navigate = useNavigate()
  const [step, setStep] = useState<'email' | 'code'>('email')
  const [email, setEmail] = useState('')
  const [code, setCode] = useState('')
  const [password, setPassword] = useState('')
  const [info, setInfo] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function sendCode(e?: FormEvent) {
    e?.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const r = await auth.requestReset(email)
      setInfo(`${r.detail} Check your spam folder too. The code is valid for 15 minutes.`)
      setStep('code')
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function reset(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await auth.confirmReset(email, code, password)
      navigate('/login', { replace: true, state: { notice: 'Your password has been changed. Log in with the new one.' } })
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-start justify-center p-4 pt-[10vh]">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center text-3xl font-bold text-brand">TaskRota</div>
        <div className="rounded-xl border border-line bg-white p-6">
          <h1 className="mb-4 text-2xl font-bold">Reset your password</h1>
          {error && <div className="mb-4"><Alert>{error}</Alert></div>}
          {step === 'email' ? (
            <form onSubmit={sendCode} className="flex flex-col gap-4">
              <p className="text-muted">Enter your e-mail address and we will send you a code.</p>
              <Field label="E-mail">{(id) => <Input id={id} type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />}</Field>
              <Button type="submit" variant="primary" disabled={busy}>{busy ? 'Sending…' : 'Send code'}</Button>
            </form>
          ) : (
            <form onSubmit={reset} className="flex flex-col gap-4">
              {info && <Alert tone="green">{info}</Alert>}
              <Field label="Code from your e-mail">
                {(id) => <Input id={id} required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} className="font-mono tracking-widest" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} />}
              </Field>
              <Field label="New password" hint="At least 8 characters.">
                {(id) => <Input id={id} type="password" required minLength={8} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />}
              </Field>
              <Button type="submit" variant="primary" disabled={busy}>{busy ? 'Saving…' : 'Set new password'}</Button>
              <button type="button" className="text-brand hover:underline" onClick={() => sendCode()} disabled={busy}>
                Send a new code
              </button>
            </form>
          )}
          <p className="mt-4 text-center text-muted"><Link to="/login" className="text-brand hover:underline">Back to log in</Link></p>
        </div>
      </div>
    </div>
  )
}
