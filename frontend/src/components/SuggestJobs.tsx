import { useState } from 'react'
import { errorMessage } from '../api/client'
import { ai } from '../api/endpoints'
import type { JobIdea } from '../api/types'
import JobForm from './JobForm'
import { Alert, Badge, Button } from './ui'

/** AI ideas for new jobs, based on the group's jobs. "Add" opens the normal form (FR-37). */
export default function SuggestJobs({ groupId, onSaved }: { groupId: number; onSaved: () => void }) {
  const [ideas, setIdeas] = useState<JobIdea[]>([])
  const [shown, setShown] = useState<string[]>([]) // every title so far, so "other ideas" are new
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string | null>(null)
  const [adding, setAdding] = useState<JobIdea | null>(null)

  async function load() {
    setBusy(true)
    setProblem(null)
    try {
      const r = await ai.newJobs(groupId, shown)
      if (r.ok) {
        setIdeas(r.ideas)
        setShown((s) => [...s, ...r.ideas.map((i) => i.draft.title)].slice(-50))
      } else {
        setProblem(r.message)
      }
    } catch (err) {
      setProblem(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const drop = (idea: JobIdea) => setIdeas((list) => list.filter((i) => i !== idea))

  return (
    <div className="mt-3 border-t border-line pt-4">
      {ideas.length > 0 && (
        <section aria-label="Suggested jobs" className="mb-3">
          <h3 className="flex items-center gap-2 font-semibold">
            Suggested jobs <Badge tone="purple">AI-generated</Badge>
          </h3>
          <ul className="mt-2">
            {ideas.map((i) => (
              <li key={i.draft.title} className="flex items-center justify-between gap-3 border-t border-line py-2">
                <div>
                  <div className="font-semibold">{i.draft.title}</div>
                  <div className="text-sm text-muted">
                    {i.draft.frequency ?? 'one-time'}
                    {i.draft.category && ` · ${i.draft.category}`} · effort {i.draft.effort_rating}/5
                  </div>
                  <div className="text-sm">{i.reason}</div>
                </div>
                <div className="flex shrink-0 gap-2">
                  <Button size="sm" variant="primary" aria-label={`Add: ${i.draft.title}`} onClick={() => setAdding(i)}>Add</Button>
                  <Button size="sm" aria-label={`Dismiss: ${i.draft.title}`} onClick={() => drop(i)}>Dismiss</Button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      {problem && <div className="mb-3"><Alert tone="amber">{problem}</Alert></div>}
      <Button onClick={load} disabled={busy}>
        {busy ? 'Thinking…' : ideas.length > 0 ? 'Suggest other jobs' : 'Suggest jobs'}
      </Button>
      {adding && (
        <JobForm
          groupId={groupId}
          draft={adding.draft}
          onClose={() => setAdding(null)}
          onSaved={() => {
            drop(adding)
            setAdding(null)
            onSaved()
          }}
        />
      )}
    </div>
  )
}
