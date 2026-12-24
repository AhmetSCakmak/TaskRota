import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { group, instance, myJobs } from './api/mocks/data'
import { server } from './api/mocks/server'
import { renderApp } from './test-utils'

test('logged-out users are sent to the login page', async () => {
  renderApp('/', { loggedIn: false })
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
})

test('wrong login shows the error; a correct one opens My jobs', async () => {
  const user = userEvent.setup()
  renderApp('/login', { loggedIn: false })
  await user.type(await screen.findByLabelText('E-mail'), 'mert@example.com')
  await user.type(screen.getByLabelText('Password'), 'wrongpass')
  await user.click(screen.getByRole('button', { name: 'Log in' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect e-mail or password')
  await user.clear(screen.getByLabelText('Password'))
  await user.type(screen.getByLabelText('Password'), 'password123')
  await user.click(screen.getByRole('button', { name: 'Log in' }))
  expect(await screen.findByRole('heading', { name: 'My jobs' })).toBeInTheDocument()
})

test('My jobs shows counts, sections and how late an overdue job is', async () => {
  renderApp('/')
  expect(await screen.findByText('Water the plants')).toBeInTheDocument()
  expect(screen.getByText('Overdue')).toBeInTheDocument()
  expect(screen.getByText('1 day late')).toBeInTheDocument()
  expect(screen.getByText('due this week').previousSibling).toHaveTextContent('2')
  expect(screen.getAllByText(/next: Ayşe/)).toHaveLength(2)
})

test('ticking a job marks it done', async () => {
  const user = userEvent.setup()
  let called = false
  server.use(
    http.post('*/api/instances/10/done', () => {
      called = true
      return HttpResponse.json(instance({ status: 'done' }))
    }),
  )
  renderApp('/')
  await user.click(await screen.findByRole('checkbox', { name: 'Mark as done: Water the plants' }))
  await waitFor(() => expect(called).toBe(true))
})

test('another member\'s job has no "Mark as done" or "Swap"', async () => {
  server.use(
    http.get('*/api/me/jobs', () =>
      HttpResponse.json({ ...myJobs, overdue_items: [instance({ can_complete: false })], today_items: [] }),
    ),
  )
  renderApp('/')
  await screen.findByText('Water the plants')
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Swap' })).not.toBeInTheDocument()
})

test('AI quick-add shows an editable draft and saves nothing until confirmed', async () => {
  const user = userEvent.setup()
  let created: unknown = null
  server.use(
    http.post('*/api/ai/quick-add', () =>
      HttpResponse.json({
        ok: true,
        message: null,
        fallback_description: null,
        draft: {
          title: 'Take out the bins', description: null, job_type: 'recurring', frequency: 'weekly',
          due_date: '2026-12-17', due_time: '20:00:00', category: 'Waste', effort_rating: 2,
          uses_all_members: true,
        },
      }),
    ),
    http.post('*/api/groups/1/jobs', async ({ request }) => {
      created = await request.json()
      return HttpResponse.json({}, { status: 201 })
    }),
  )
  renderApp('/')
  await user.type(await screen.findByLabelText('Describe a job'), 'bins every thursday 8pm')
  await user.click(screen.getByRole('button', { name: 'Draft job' }))
  const dialog = await screen.findByRole('dialog', { name: 'New job' })
  expect(within(dialog).getByText('AI draft')).toBeInTheDocument()
  expect(within(dialog).getByLabelText('Title')).toHaveValue('Take out the bins')
  expect(created).toBeNull()
  await user.clear(within(dialog).getByLabelText('Title'))
  await user.type(within(dialog).getByLabelText('Title'), 'Bins')
  await waitFor(() => expect(within(dialog).getByRole('checkbox', { name: 'Ayşe' })).toBeChecked())
  await user.click(within(dialog).getByRole('button', { name: 'Save job' }))
  await waitFor(() => expect(created).toMatchObject({ title: 'Bins', frequency: 'weekly', start_date: '2026-12-17', due_time: '20:00', category: 'Waste' }))
})

test('when AI fails the normal form opens with the text as description', async () => {
  const user = userEvent.setup()
  server.use(
    http.post('*/api/ai/quick-add', () =>
      HttpResponse.json({ ok: false, draft: null, fallback_description: 'do the bins', message: 'AI could not create a draft.' }),
    ),
  )
  renderApp('/')
  await user.type(await screen.findByLabelText('Describe a job'), 'do the bins')
  await user.click(screen.getByRole('button', { name: 'Draft job' }))
  const dialog = await screen.findByRole('dialog', { name: 'New job' })
  expect(within(dialog).getByText('AI could not create a draft.')).toBeInTheDocument()
  expect(within(dialog).getByLabelText('Description (optional)')).toHaveValue('do the bins')
})

test('members do not see owner-only actions on the group page', async () => {
  renderApp('/groups/1')
  expect(await screen.findByRole('heading', { name: 'Kadıköy Flat' })).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Group settings' })).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Remove' })).not.toBeInTheDocument()
})

test('the owner sees Group settings and Remove buttons', async () => {
  server.use(http.get('*/api/groups/1', () => HttpResponse.json({ ...group, role: 'owner' })))
  renderApp('/groups/1')
  expect(await screen.findByRole('button', { name: 'Group settings' })).toBeInTheDocument()
  expect(screen.getAllByRole('button', { name: 'Remove' })).toHaveLength(2)
})

test('over the AI limit the normal form opens with the text', async () => {
  const user = userEvent.setup()
  server.use(
    http.post('*/api/ai/quick-add', () =>
      HttpResponse.json({ detail: 'You have used AI quick-add a lot recently.' }, { status: 429 }),
    ),
  )
  renderApp('/')
  await user.type(await screen.findByLabelText('Describe a job'), 'water plants')
  await user.click(screen.getByRole('button', { name: 'Draft job' }))
  const dialog = await screen.findByRole('dialog', { name: 'New job' })
  expect(within(dialog).getByText(/used AI quick-add a lot/)).toBeInTheDocument()
  expect(within(dialog).getByLabelText('Description (optional)')).toHaveValue('water plants')
})

test('a finished overdue job leaves Overdue and can be undone under Done today', async () => {
  const user = userEvent.setup()
  let done = true
  const finished = instance({ status: 'done', is_overdue: false, done_at: '2026-12-16T09:00:00', can_complete: false })
  server.use(
    http.get('*/api/me/jobs', () =>
      HttpResponse.json({ ...myJobs, overdue_items: done ? [] : [instance()], today_items: done ? [finished] : [] }),
    ),
    http.post('*/api/instances/10/undo', () => {
      done = false
      return HttpResponse.json(instance())
    }),
  )
  renderApp('/')
  expect(await screen.findByRole('heading', { name: 'Done today' })).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Overdue' })).not.toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Today' })).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Undo done: Water the plants' }))
  expect(await screen.findByRole('heading', { name: 'Overdue' })).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Done today' })).not.toBeInTheDocument()
})

const existingJob = {
  job_id: 5, group_id: 1, title: 'Take out the bins', description: null, category: 'Waste', effort_rating: 2,
  job_type: 'recurring', frequency: 'weekly', start_date: '2026-12-17', due_time: '20:00:00',
  uses_all_members: true, created_by: 1, participants: [],
}
const idea = (title: string) => ({
  reason: 'Goes with taking out the bins.',
  draft: {
    title, description: null, job_type: 'recurring', frequency: 'monthly', due_date: null, due_time: null,
    category: 'Waste', effort_rating: 3, uses_all_members: true,
  },
})

test('suggested jobs open the form, and are saved only when confirmed', async () => {
  const user = userEvent.setup()
  let created: unknown = null
  const asked: unknown[] = []
  server.use(
    http.get('*/api/groups/1/jobs', () => HttpResponse.json([existingJob])),
    http.post('*/api/ai/new-jobs', async ({ request }) => {
      asked.push(await request.json())
      return HttpResponse.json({ ok: true, message: null, ideas: [idea('Clean the bin'), idea('Buy bin bags')] })
    }),
    http.post('*/api/groups/1/jobs', async ({ request }) => {
      created = await request.json()
      return HttpResponse.json({}, { status: 201 })
    }),
  )
  renderApp('/groups/1')
  await user.click(await screen.findByRole('button', { name: 'Suggest jobs' }))
  await user.click(await screen.findByRole('button', { name: 'Add: Clean the bin' }))
  const dialog = await screen.findByRole('dialog', { name: 'New job' })
  expect(within(dialog).getByLabelText('Title')).toHaveValue('Clean the bin')
  expect(created).toBeNull()
  await waitFor(() => expect(within(dialog).getByRole('checkbox', { name: 'Ayşe' })).toBeChecked())
  await user.click(within(dialog).getByRole('button', { name: 'Save job' }))
  await waitFor(() => expect(created).toMatchObject({ title: 'Clean the bin', frequency: 'monthly', category: 'Waste', effort_rating: 3 }))
  await waitFor(() => expect(screen.queryByText('Clean the bin')).not.toBeInTheDocument())
  await user.click(screen.getByRole('button', { name: 'Dismiss: Buy bin bags' }))
  expect(screen.queryByText('Buy bin bags')).not.toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Suggest jobs' }))
  await waitFor(() => expect(asked).toEqual([
    { group_id: 1, exclude: [] },
    { group_id: 1, exclude: ['Clean the bin', 'Buy bin bags'] },
  ]))
})

test('"Suggest jobs" says so when the AI fails, and is hidden without jobs or AI', async () => {
  const user = userEvent.setup()
  server.use(
    http.get('*/api/groups/1/jobs', () => HttpResponse.json([existingJob])),
    http.post('*/api/ai/new-jobs', () => HttpResponse.json({ ok: false, ideas: [], message: 'AI could not suggest jobs right now.' })),
  )
  const first = renderApp('/groups/1')
  await user.click(await screen.findByRole('button', { name: 'Suggest jobs' }))
  expect(await screen.findByText('AI could not suggest jobs right now.')).toBeInTheDocument()
  first.unmount()
  server.use(http.get('*/api/groups/1', () => HttpResponse.json({ ...group, ai_enabled: false })))
  const second = renderApp('/groups/1')
  await screen.findByText('Take out the bins')
  expect(screen.queryByRole('button', { name: 'Suggest jobs' })).not.toBeInTheDocument()
  second.unmount()
  server.use(
    http.get('*/api/groups/1', () => HttpResponse.json(group)),
    http.get('*/api/groups/1/jobs', () => HttpResponse.json([])),
  )
  renderApp('/groups/1')
  await screen.findByText(/No jobs yet/)
  expect(screen.queryByRole('button', { name: 'Suggest jobs' })).not.toBeInTheDocument()
})
