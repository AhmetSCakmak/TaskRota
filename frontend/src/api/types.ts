// Shapes returned by the backend (see backend/app/schemas.py).

export interface UserBrief {
  user_id: number
  first_name: string
  last_name: string
}

export interface User extends UserBrief {
  email: string
  reminder_emails: boolean
  digest_emails: boolean
}

export type Role = 'owner' | 'member'

export interface GroupSummary {
  group_id: number
  name: string
  role: Role
  member_count: number
  is_new: boolean
}

export interface Member extends UserBrief {
  role: Role
  joined_at: string
  effort_share: number
}

export interface Group {
  group_id: number
  name: string
  invite_code: string
  time_zone: string
  ai_enabled: boolean
  summary_email_enabled: boolean
  role: Role
  members: Member[]
  recurring_job_count: number
  open_job_count: number
}

export interface Invitation {
  invitation_id: number
  email: string
  status: string
  sent_at: string
  expires_at: string
  invited_by: number
}

export type JobType = 'one-time' | 'recurring'
export type Frequency = 'daily' | 'weekly' | 'monthly'

export interface Job {
  job_id: number
  group_id: number
  title: string
  description: string | null
  category: string | null
  effort_rating: number
  job_type: JobType
  frequency: Frequency | null
  start_date: string | null
  due_time: string | null
  uses_all_members: boolean
  created_by: number | null
  participants: UserBrief[]
}

export interface JobInput {
  title: string
  description?: string | null
  category?: string | null
  effort_rating: number
  job_type: JobType
  due_at?: string | null
  assignee_id?: number | null
  frequency?: Frequency | null
  start_date?: string | null
  due_time?: string | null
  participant_ids?: number[] | null
}

export interface Instance {
  instance_id: number
  job_id: number
  group_id: number
  group_name: string
  title: string
  category: string | null
  job_type: JobType
  frequency: Frequency | null
  effort_rating: number
  due_at: string
  due_local: string
  status: 'unassigned' | 'assigned' | 'done'
  is_overdue: boolean
  days_late: number
  done_at: string | null
  assignee: UserBrief | null
  turn_holder: UserBrief | null
  next_member: UserBrief | null
  swapped_from: UserBrief | null
  can_complete: boolean
  can_edit: boolean
}

export interface MyJobs {
  due_today: number
  due_this_week: number
  overdue: number
  done_this_month: number
  open_jobs: number
  overdue_items: Instance[]
  today_items: Instance[]
  later_items: Instance[]
}

export type RequestStatus = 'pending' | 'accepted' | 'rejected' | 'cancelled' | 'expired'

export interface SwapRequest {
  request_id: number
  type: 'swap' | 'skip'
  status: RequestStatus
  group_id: number
  group_name: string
  instance: Instance
  return_instance: Instance | null
  requester: UserBrief
  target: UserBrief | null
  sent_to_everyone: boolean
  message: string | null
  created_at: string
  resolved_at: string | null
  share_now: number | null
  share_after: number | null
}

export interface RequestLists {
  incoming: SwapRequest[]
  sent: SwapRequest[]
  past: SwapRequest[]
}

export interface HistoryItem {
  history_id: number
  instance_id: number
  title: string
  category: string | null
  member: UserBrief | null
  swapped_from: UserBrief | null
  outcome: 'completed' | 'skipped'
  recorded_at: string
  effort_rating: number
  is_late: boolean
  days_late: number
}

export interface HistoryPage {
  items: HistoryItem[]
  next_offset: number | null
}

export interface MemberStat {
  user_id: number
  name: string
  effort_points: number
  completed: number
  share: number
}

export interface Stats {
  period_start: string
  period_end: string
  due: number
  completed: number
  on_time_rate: number | null
  completed_late: number
  swaps: number
  skips: number
  my_share: number
  fair_share: number
  members: MemberStat[]
  my_categories: Record<string, number>
}

export interface AIDraft {
  title: string
  description: string | null
  job_type: JobType
  frequency: Frequency | null
  due_date: string | null
  due_time: string | null
  category: string | null
  effort_rating: number
  uses_all_members: boolean
}

export interface QuickAddResult {
  ok: boolean
  draft: AIDraft | null
  fallback_description: string | null
  message: string | null
}

export interface JobIdea {
  reason: string
  draft: AIDraft
}

export interface NewJobsResult {
  ok: boolean
  ideas: JobIdea[]
  message: string | null
}

export interface WeeklySummary {
  group_id: number
  group_name: string
  week_start: string
  summary_text: string | null
  ai_generated: boolean
  metrics: {
    fair_share: number
    members: { user_id: number; name: string; share: number; completed: number }[]
  }
}
