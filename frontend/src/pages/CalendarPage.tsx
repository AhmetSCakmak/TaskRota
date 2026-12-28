import { useState } from 'react'
import { Link } from 'react-router-dom'
import { instances } from '../api/endpoints'
import Calendar from '../components/Calendar'
import { Badge, Card, PageHeader } from '../components/ui'
import { groupTone } from '../lib/style'
import { useAuth } from '../features/auth/AuthContext'
import { useAppData } from '../features/AppData'
import { isoDate, localDate, time } from '../lib/dates'
import { useLoad } from '../lib/useLoad'

/** FR-57: the user's turns across all groups. */
export default function CalendarPage() {
  const { user } = useAuth()
  const { groups } = useAppData()
  const [hidden, setHidden] = useState<number[]>([])
  const [others, setOthers] = useState(false)
  const today = isoDate(new Date())
  const todays = useLoad(() => instances.myCalendar(today, today, false), [today])

  const load = async (from: string, to: string) =>
    (await instances.myCalendar(from, to, others)).filter((i) => !hidden.includes(i.group_id))

  return (
    <>
      <PageHeader title="My calendar" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
        <Card>
          <Calendar mode="groups" viewerId={user!.user_id} load={load} reloadKey={`${hidden.join()}-${others}`} />
        </Card>
        <div className="flex flex-col gap-6">
          <Card title="Show">
            <div className="flex flex-col gap-2">
              {groups.map((g) => (
                <label key={g.group_id} className="flex items-center gap-2">
                  <input type="checkbox" className="size-4 accent-brand" checked={!hidden.includes(g.group_id)}
                    onChange={() => setHidden((h) => (h.includes(g.group_id) ? h.filter((x) => x !== g.group_id) : [...h, g.group_id]))} />
                  <Badge tone={groupTone(g.group_id)}>{g.name}</Badge>
                </label>
              ))}
              <label className="mt-2 flex items-center gap-2 border-t border-line pt-3">
                <input type="checkbox" className="size-4 accent-brand" checked={others} onChange={(e) => setOthers(e.target.checked)} />
                Also show other members' turns
              </label>
            </div>
          </Card>
          <Card title="Today">
            {!todays.data?.length ? <p className="text-muted">Nothing due today.</p> : (
              <ul>
                {todays.data.map((i) => (
                  <li key={i.instance_id} className="flex justify-between gap-2 border-t border-line py-2">
                    <span className={i.status === 'done' ? 'text-muted line-through' : ''}>{time(localDate(i.due_local))} {i.title}</span>
                    <Badge tone={groupTone(i.group_id)}>{i.group_name}</Badge>
                  </li>
                ))}
              </ul>
            )}
            <Link to="/" className="mt-3 block text-brand underline">Go to My jobs</Link>
          </Card>
        </div>
      </div>
    </>
  )
}
