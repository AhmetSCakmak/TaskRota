import { useState } from 'react'
import { errorMessage } from '../api/client'
import { instances } from '../api/endpoints'
import type { Instance } from '../api/types'
import { dateTime, lateLabel, localDate, time, utcDate } from '../lib/dates'
import SwapDialog from './SwapDialog'
import { Badge, Button } from './ui'
import { cx, groupTone } from '../lib/style'

/**
 * One turn on "My jobs": tick to mark done, undo, swap (FR-19, FR-21, FR-22).
 * Below xl the effort, due time and button go on a second line, under the title.
 */
export default function InstanceRow({
  inst,
  onChange,
  todayView,
}: {
  inst: Instance
  onChange: () => void
  todayView?: boolean
}) {
  const [swap, setSwap] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const done = inst.status === 'done'
  const due = localDate(inst.due_local)
  // The box ticks at once; the server's answer then confirms it or the tick is undone.
  const [wanted, setWanted] = useState<boolean | null>(null)
  const checked = wanted ?? done

  async function toggle() {
    setError(null)
    setWanted(!done)
    try {
      await (done ? instances.undo(inst.instance_id) : instances.done(inst.instance_id))
      onChange()
    } catch (e) {
      setWanted(null)
      setError(errorMessage(e))
    }
  }

  return (
    <li className={cx('flex flex-wrap items-center gap-3 border-t border-line py-3', inst.is_overdue && 'border-l-4 border-l-red-700 pl-3')}>
      {(inst.can_complete || done) && (
        <input
          type="checkbox"
          className="size-5 accent-brand"
          checked={checked}
          onChange={toggle}
          aria-label={done ? `Undo: ${inst.title}` : `Mark as done: ${inst.title}`}
        />
      )}
      <div className="min-w-0 basis-[calc(100%-2rem)] wrap-break-word xl:flex-1">
        <div className={cx('font-semibold', done && 'text-muted line-through')}>{inst.title}</div>
        <div className="flex flex-wrap items-center gap-x-2 text-sm text-muted">
          <Badge tone={groupTone(inst.group_id)}>{inst.group_name}</Badge>
          <span>{inst.job_type === 'recurring' ? inst.frequency : 'one-time'}</span>
          {inst.next_member && <span>· next: {inst.next_member.first_name}</span>}
          {inst.swapped_from && <span>· swapped from {inst.swapped_from.first_name}</span>}
        </div>
        {error && <p className="text-sm text-red-700" role="alert">{error}</p>}
      </div>
      <span className="ml-8 xl:ml-0"><Badge>Effort {inst.effort_rating}/5</Badge></span>
      <div className="flex-1 text-sm xl:w-40 xl:flex-none xl:text-right xl:text-base">
        {done && inst.done_at ? (
          <span>Done at {time(utcDate(inst.done_at))}</span>
        ) : (
          <>
            <div>{todayView ? time(due) : dateTime(due)}</div>
            {inst.is_overdue && <Badge tone="red">{lateLabel(inst.days_late)}</Badge>}
          </>
        )}
      </div>
      {done && <Button size="sm" onClick={toggle} aria-label={`Undo done: ${inst.title}`}>Undo</Button>}
      {!done && inst.can_complete && <Button size="sm" onClick={() => setSwap(true)}>Swap</Button>}
      {swap && (
        <SwapDialog
          instance={inst}
          onClose={() => setSwap(false)}
          onSent={() => {
            setSwap(false)
            onChange()
          }}
        />
      )}
    </li>
  )
}
