// The backend sends `due_local` as the group's wall-clock time without a zone, and UTC times
// (done_at, created_at, ...) without a zone. These helpers keep the two apart.

const pad = (n: number) => String(n).padStart(2, '0')

/** A group-local time such as "2026-12-17T20:00:00", read as wall-clock time. */
export const localDate = (s: string) => new Date(s.length === 10 ? `${s}T00:00:00` : s)

/** A UTC time from the backend, shown in the browser's time zone. */
export const utcDate = (s: string) => new Date(s.endsWith('Z') ? s : `${s}Z`)

export const isoDate = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

export const sameDay = (a: Date, b: Date) => isoDate(a) === isoDate(b)

export const addDays = (d: Date, n: number) => {
  const x = new Date(d)
  x.setDate(x.getDate() + n)
  return x
}

/** Monday of the week containing d. */
export const startOfWeek = (d: Date) => {
  const x = new Date(d.getFullYear(), d.getMonth(), d.getDate())
  return addDays(x, -((x.getDay() + 6) % 7))
}

export const time = (d: Date) => `${pad(d.getHours())}:${pad(d.getMinutes())}`

export const dayLabel = (d: Date) =>
  d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })

export const longDate = (d: Date) =>
  d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })

export const monthLabel = (d: Date) =>
  d.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })

export const dateTime = (d: Date) => `${dayLabel(d)}, ${time(d)}`

export const lateLabel = (days: number) => (days === 1 ? '1 day late' : `${days} days late`)

export const percent = (x: number) => `${Math.round(x * 100)} %`
