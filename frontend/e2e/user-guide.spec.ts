import { expect, test } from '@playwright/test'
import type { APIRequestContext, Page } from '@playwright/test'

// Takes the screenshots of the user guide (FR-50) from seeded demo data.
// Run: GUIDE=1 PYTHON=.venv/bin/python npx playwright test user-guide --project=desktop
// Images go to public/guide/ (shown on the Help page) and are used by docs/USER_GUIDE.md.
test.skip(!process.env.GUIDE, 'Only when regenerating the user guide (GUIDE=1)')
test.use({ viewport: { width: 1280, height: 860 } })

const API = 'http://localhost:8000/api'
const PASSWORD = 'guide-demo-pass-1'
const shot = (page: Page, name: string) => page.screenshot({ path: `public/guide/${name}.png` })
const pad = (n: number) => String(n).padStart(2, '0')
const day = (offset: number) => {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

async function account(api: APIRequestContext, first: string, last: string) {
  const email = `${first.toLowerCase()}-${Date.now()}@example.com`
  await api.post(`${API}/auth/register`, { data: { first_name: first, last_name: last, email, password: PASSWORD } })
  const r = await api.post(`${API}/auth/login`, { data: { email, password: PASSWORD } })
  const token = (await r.json()).access_token as string
  return { email, headers: { Authorization: `Bearer ${token}` } }
}

test('user guide screenshots', async ({ page, request }) => {
  const elif = await account(request, 'Elif', 'Kaya')
  const mert = await account(request, 'Mert', 'Yılmaz')
  const ayse = await account(request, 'Ayşe', 'Demir')
  const g = await (await request.post(`${API}/groups`, { data: { name: 'Kadıköy Flat' }, headers: elif.headers })).json()
  for (const u of [mert, ayse]) await request.post(`${API}/groups/join`, { data: { invite_code: g.invite_code }, headers: u.headers })
  const job = (data: object, h = elif.headers) => request.post(`${API}/groups/${g.group_id}/jobs`, { data, headers: h })
  await job({ title: 'Take out the bins', category: 'Waste', effort_rating: 2, job_type: 'recurring', frequency: 'weekly', start_date: day(1), due_time: '20:00' })
  await job({ title: 'Clean the kitchen', category: 'Kitchen', effort_rating: 3, job_type: 'recurring', frequency: 'weekly', start_date: day(2), due_time: '19:00' })
  await job({ title: 'Vacuum the hallway', category: 'Cleaning', effort_rating: 3, job_type: 'recurring', frequency: 'weekly', start_date: day(3), due_time: '18:00' })
  await job({ title: 'Buy light bulbs', category: 'Shopping', effort_rating: 1, job_type: 'one-time', due_at: `${day(2)}T18:00:00` })
  await job({ title: 'Pay the internet bill', category: 'Admin', effort_rating: 1, job_type: 'one-time', due_at: `${day(0)}T23:30:00`, assignee_id: g.members[0].user_id })
  // Mert asks Elif to swap the bins
  const mertJobs = await (await request.get(`${API}/groups/${g.group_id}/instances`, { headers: mert.headers })).json()
  const mertTurn = mertJobs.find((i: { assignee: { first_name: string } | null }) => i.assignee?.first_name === 'Mert')
  if (mertTurn) {
    await request.post(`${API}/requests`, { headers: mert.headers, data: { instance_id: mertTurn.instance_id, type: 'swap', target_id: g.members[0].user_id, message: 'I have an exam that evening.' } })
  }

  // Log in as Elif
  await page.goto('/login')
  await shot(page, 'login')
  await page.getByLabel('E-mail').fill(elif.email)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByRole('heading', { name: 'My jobs' })).toBeVisible()
  await page.getByRole('checkbox', { name: 'Mark as done: Pay the internet bill' }).check()
  await expect(page.getByText(/^Done at/)).toBeVisible()
  await shot(page, 'my-jobs')

  await page.getByRole('button', { name: 'New job' }).click()
  await page.getByRole('dialog').getByLabel('Title').fill('Water the plants')
  await page.getByRole('dialog').getByLabel('Recurring').check()
  await shot(page, 'new-job')
  await page.keyboard.press('Escape')

  await page.goto(`/groups/${g.group_id}`)
  await expect(page.getByRole('heading', { name: 'Kadıköy Flat' })).toBeVisible()
  await shot(page, 'group-page')
  await page.getByRole('button', { name: 'Group settings' }).click()
  await shot(page, 'group-settings')
  await page.keyboard.press('Escape')

  await page.goto('/calendar')
  await expect(page.getByText('Also show')).toBeVisible()
  await shot(page, 'my-calendar')

  await page.goto('/requests')
  await expect(page.getByRole('heading', { name: 'Waiting for you' })).toBeVisible()
  await shot(page, 'swap-requests')

  await page.goto('/history')
  await expect(page.getByText('Effort points by member')).toBeVisible()
  await shot(page, 'history-stats')

  await page.goto('/profile')
  await shot(page, 'profile')
})
