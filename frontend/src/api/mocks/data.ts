import type { Group, GroupSummary, Instance, MyJobs, User } from '../types'

export const me: User = {
  user_id: 2, first_name: 'Mert', last_name: 'Yılmaz', email: 'mert@example.com',
  reminder_emails: true, digest_emails: true,
}

const brief = (user_id: number, first_name: string) => ({ user_id, first_name, last_name: 'X' })
export const elif = brief(1, 'Elif')
export const mert = brief(2, 'Mert')
export const ayse = brief(3, 'Ayşe')

export const groupList: GroupSummary[] = [
  { group_id: 1, name: 'Kadıköy Flat', role: 'member', member_count: 3, is_new: false },
]

export const group: Group = {
  group_id: 1, name: 'Kadıköy Flat', invite_code: 'ABCD2345', time_zone: 'Europe/Istanbul',
  ai_enabled: true, summary_email_enabled: false, role: 'member',
  members: [
    { ...elif, role: 'owner', joined_at: '2026-12-01T10:00:00', effort_share: 0.5 },
    { ...mert, role: 'member', joined_at: '2026-12-01T11:00:00', effort_share: 0.3 },
    { ...ayse, role: 'member', joined_at: '2026-12-01T12:00:00', effort_share: 0.2 },
  ],
  recurring_job_count: 1, open_job_count: 0,
}

export function instance(over: Partial<Instance> = {}): Instance {
  return {
    instance_id: 10, job_id: 5, group_id: 1, group_name: 'Kadıköy Flat', title: 'Water the plants',
    category: null, job_type: 'recurring', frequency: 'weekly', effort_rating: 1,
    due_at: '2026-12-15T17:00:00', due_local: '2026-12-15T20:00:00', status: 'assigned',
    is_overdue: true, days_late: 1, done_at: null, assignee: mert, turn_holder: mert,
    next_member: ayse, swapped_from: null, can_complete: true, can_edit: false,
    ...over,
  }
}

export const myJobs: MyJobs = {
  due_today: 1, due_this_week: 2, overdue: 1, done_this_month: 5, open_jobs: 0,
  overdue_items: [instance()],
  today_items: [instance({ instance_id: 11, title: 'Charge camera batteries', is_overdue: false, days_late: 0, due_local: '2026-12-16T18:00:00' })],
  later_items: [],
}
