import { useState } from 'react'
import { errorMessage } from '../api/client'
import { Button, Field, Input } from './ui'

/** A 6-digit e-mail code input with a "Send code" button. */
export default function CodeField({
  value,
  onChange,
  send,
  disabled,
}: {
  value: string
  onChange: (v: string) => void
  send: () => Promise<{ detail: string }>
  disabled?: boolean
}) {
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  async function onSend() {
    setBusy(true)
    try {
      const r = await send()
      setNote({ ok: true, text: `${r.detail} It is valid for 15 minutes.` })
    } catch (e) {
      setNote({ ok: false, text: errorMessage(e) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <Field label="Code from your e-mail">
      {(id) => (
        <>
          <div className="flex gap-2">
            <Input
              id={id}
              required
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9]{6}"
              maxLength={6}
              placeholder="6 digits"
              className="w-36 font-mono tracking-widest"
              value={value}
              onChange={(e) => onChange(e.target.value.replace(/\D/g, ''))}
            />
            <Button onClick={onSend} disabled={busy || disabled}>
              {busy ? 'Sending…' : note?.ok ? 'Send a new code' : 'Send code'}
            </Button>
          </div>
          {note && (
            <p role={note.ok ? 'status' : 'alert'} className={`text-sm ${note.ok ? 'text-muted' : 'text-red-700'}`}>
              {note.text}
            </p>
          )}
        </>
      )}
    </Field>
  )
}
