import { HttpResponse, http } from 'msw'
import { group, groupList, me, myJobs } from './data'

export const handlers = [
  http.post('*/api/auth/login', async ({ request }) => {
    const body = (await request.json()) as { password: string }
    return body.password === 'password123'
      ? HttpResponse.json({ access_token: 'test-token', token_type: 'bearer' })
      : HttpResponse.json({ detail: 'Incorrect e-mail or password' }, { status: 401 })
  }),
  http.get('*/api/me', () => HttpResponse.json(me)),
  http.get('*/api/groups', () => HttpResponse.json(groupList)),
  http.get('*/api/groups/1', () => HttpResponse.json(group)),
  http.get('*/api/groups/1/instances', () => HttpResponse.json([])),
  http.get('*/api/groups/1/open-jobs', () => HttpResponse.json([])),
  http.get('*/api/groups/1/jobs', () => HttpResponse.json([])),
  http.get('*/api/groups/1/invitations', () => HttpResponse.json([])),
  http.get('*/api/categories', () => HttpResponse.json(['Cleaning', 'Kitchen', 'Waste'])),
  http.get('*/api/requests/count', () => HttpResponse.json({ pending: 0 })),
  http.get('*/api/requests', () => HttpResponse.json({ incoming: [], sent: [], past: [] })),
  http.get('*/api/me/jobs', () => HttpResponse.json(myJobs)),
  http.get('*/api/ai/summaries', () => HttpResponse.json([])),
  http.post('*/api/ai/suggest', () => HttpResponse.json({ category: null, effort_rating: 2, from_ai: false })),
]
