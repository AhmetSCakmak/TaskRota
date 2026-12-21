import { useState } from 'react'
import type { FormEvent } from 'react'
import axios from 'axios'
import { errorMessage } from '../api/client'
import { ai } from '../api/endpoints'
import type { AIDraft } from '../api/types'
import { useAppData } from '../features/AppData'
import JobForm from './JobForm'
import { Alert, Button, Card, Input, Select } from './ui'

/** AI quick-add (FR-36 to FR-39): text in, an editable draft out, saved only on confirm. */
export default function QuickAdd({ groupId, onSaved }: { groupId?: number; onSaved: () => void }) {
  const { groups } = useAppData()
  const [text, setText] = useState('')
  const [gid, setGid] = useState<number | undefined>(groupId)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [form, setForm] = useState<{ draft: AIDraft | null; fallback: string | null; notice: string | null } | null>(null)
  const chosen = groupId ?? gid ?? groups[0]?.group_id

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!chosen) return
    setBusy(true)
    setError(null)
    try {
      const r = await ai.quickAdd(chosen, text)
      setForm(r.ok ? { draft: r.draft, fallback: null, notice: null } : { draft: null, fallback: r.fallback_description, notice: r.message })
    } catch (err) {
      // NFR-14: over the AI limit -> the normal form with the text, like any other AI failure
      if (axios.isAxiosError(err) && err.response?.status === 429) {
        setForm({ draft: null, fallback: text, notice: errorMessage(err) })
      } else {
        setError(errorMessage(err))
      }
    } finally {
      setBusy(false)
    }
  }

  if (groups.length === 0) return null

  return (
    <Card title="AI quick-add">
      <form onSubmit={submit} className="flex flex-col gap-3 sm:flex-row">
        <label className="sr-only" htmlFor="quick-add-text">Describe a job</label>
        <Input
          id="quick-add-text"
          required
          minLength={3}
          maxLength={1000}
          placeholder="Describe a job, e.g. “Take out the bins every Monday evening”"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        {!groupId && groups.length > 1 && (
          <Select aria-label="Group" className="sm:w-56" value={chosen} onChange={(e) => setGid(Number(e.target.value))}>
            {groups.map((g) => <option key={g.group_id} value={g.group_id}>{g.name}</option>)}
          </Select>
        )}
        <Button type="submit" variant="primary" disabled={busy} className="shrink-0">
          {busy ? 'Drafting…' : 'Draft job'}
        </Button>
      </form>
      {error && <div className="mt-3"><Alert>{error}</Alert></div>}
      {form && (
        <JobForm
          groupId={chosen}
          draft={form.draft}
          fallbackText={form.fallback}
          notice={form.notice}
          onClose={() => setForm(null)}
          onSaved={() => {
            setForm(null)
            setText('')
            onSaved()
          }}
        />
      )}
    </Card>
  )
}
