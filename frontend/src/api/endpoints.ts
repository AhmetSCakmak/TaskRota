import { api } from './client'
import type {
  Group,
  GroupSummary,
  HistoryPage,
  Instance,
  Invitation,
  Job,
  JobInput,
  MyJobs,
  NewJobsResult,
  QuickAddResult,
  RequestLists,
  Stats,
  SwapRequest,
  User,
  WeeklySummary,
} from './types'

const data = <T,>(p: Promise<{ data: T }>) => p.then((r) => r.data)

export const auth = {
  register: (b: { first_name: string; last_name: string; email: string; password: string }) =>
    data<User>(api.post('/auth/register', b)),
  login: (email: string, password: string) =>
    data<{ access_token: string }>(api.post('/auth/login', { email, password })),
  me: () => data<User>(api.get('/me')),
  updateMe: (b: Partial<Omit<User, 'user_id'>>) => data<User>(api.patch('/me', b)),
  /** E-mails a 6-digit code that confirms a password change or deleting the account. */
  sendCode: (purpose: 'change_password' | 'delete_account') =>
    data<{ detail: string }>(api.post('/me/codes', { purpose })),
  /** Returns a new token; every other session is logged out. */
  changePassword: (current_password: string, new_password: string, code: string) =>
    data<{ access_token: string }>(api.post('/me/password', { current_password, new_password, code })),
  deleteAccount: (password: string, code: string) => api.post('/me/delete', { password, code }),
  requestReset: (email: string) => data<{ detail: string }>(api.post('/auth/password-reset', { email })),
  confirmReset: (email: string, code: string, new_password: string) =>
    api.post('/auth/password-reset/confirm', { email, code, new_password }),
}

export const groups = {
  mine: () => data<GroupSummary[]>(api.get('/groups')),
  get: (id: number) => data<Group>(api.get(`/groups/${id}`)),
  create: (name: string) => data<Group>(api.post('/groups', { name })),
  join: (invite_code: string) => data<Group>(api.post('/groups/join', { invite_code })),
  update: (id: number, b: Partial<Pick<Group, 'name' | 'ai_enabled' | 'summary_email_enabled'>>) =>
    data<Group>(api.patch(`/groups/${id}`, b)),
  remove: (id: number) => api.delete(`/groups/${id}`),
  leave: (id: number) => api.post(`/groups/${id}/leave`),
  removeMember: (id: number, userId: number) => api.delete(`/groups/${id}/members/${userId}`),
  transfer: (id: number, user_id: number) =>
    data<Group>(api.post(`/groups/${id}/transfer`, { user_id })),
  regenerateCode: (id: number) => data<Group>(api.post(`/groups/${id}/invite-code`)),
  invitations: (id: number) => data<Invitation[]>(api.get(`/groups/${id}/invitations`)),
  invite: (id: number, email: string) =>
    data<Invitation>(api.post(`/groups/${id}/invitations`, { email })),
  cancelInvitation: (id: number, invId: number) =>
    api.delete(`/groups/${id}/invitations/${invId}`),
  acceptInvitation: (token: string) =>
    data<Group>(api.post('/groups/invitations/accept', { token })),
}

export const jobs = {
  categories: () => data<string[]>(api.get('/categories')),
  list: (groupId: number) => data<Job[]>(api.get(`/groups/${groupId}/jobs`)),
  get: (id: number) => data<Job>(api.get(`/jobs/${id}`)),
  create: (groupId: number, b: JobInput) => data<Job>(api.post(`/groups/${groupId}/jobs`, b)),
  update: (id: number, b: Record<string, unknown>) => data<Job>(api.patch(`/jobs/${id}`, b)),
  remove: (id: number) => api.delete(`/jobs/${id}`),
}

export const instances = {
  ofGroup: (groupId: number, from?: string, to?: string) =>
    data<Instance[]>(api.get(`/groups/${groupId}/instances`, { params: { from, to } })),
  open: (groupId: number) => data<Instance[]>(api.get(`/groups/${groupId}/open-jobs`)),
  claim: (id: number) => data<Instance>(api.post(`/instances/${id}/claim`)),
  done: (id: number) => data<Instance>(api.post(`/instances/${id}/done`)),
  undo: (id: number) => data<Instance>(api.post(`/instances/${id}/undo`)),
  myJobs: (groupId?: number) =>
    data<MyJobs>(api.get('/me/jobs', { params: { group_id: groupId } })),
  myCalendar: (from: string, to: string, includeOthers: boolean) =>
    data<Instance[]>(
      api.get('/me/calendar', { params: { from, to, include_others: includeOthers } }),
    ),
}

export const requests = {
  list: () => data<RequestLists>(api.get('/requests')),
  count: () => data<{ pending: number }>(api.get('/requests/count')),
  create: (b: {
    instance_id: number
    type: 'swap' | 'skip'
    target_id?: number | null
    return_instance_id?: number | null
    message?: string | null
  }) => data<SwapRequest>(api.post('/requests', b)),
  accept: (id: number, return_instance_id?: number | null) =>
    data<SwapRequest>(api.post(`/requests/${id}/accept`, { return_instance_id })),
  reject: (id: number) => data<SwapRequest>(api.post(`/requests/${id}/reject`)),
  cancel: (id: number) => data<SwapRequest>(api.post(`/requests/${id}/cancel`)),
}

/** A history period: the last N days, or a custom range (dates in the group's time zone). */
export interface Period {
  days?: number
  from?: string
  to?: string
}

export const history = {
  list: (groupId: number, period: Period, p: { only_me?: boolean; offset?: number }) =>
    data<HistoryPage>(api.get(`/groups/${groupId}/history`, { params: { ...period, ...p } })),
  stats: (groupId: number, period: Period) =>
    data<Stats>(api.get(`/groups/${groupId}/stats`, { params: period })),
}

export const ai = {
  quickAdd: (group_id: number, text: string) =>
    data<QuickAddResult>(api.post('/ai/quick-add', { group_id, text }, { timeout: 30000 })),
  /** Ideas for new jobs based on the group's jobs; `exclude` holds titles already shown. */
  newJobs: (group_id: number, exclude: string[]) =>
    data<NewJobsResult>(api.post('/ai/new-jobs', { group_id, exclude }, { timeout: 30000 })),
  suggest: (group_id: number, title: string, description?: string | null) =>
    data<{ category: string | null; effort_rating: number; from_ai: boolean }>(
      api.post('/ai/suggest', { group_id, title, description }),
    ),
  summaries: () => data<WeeklySummary[]>(api.get('/ai/summaries')),
}
