import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { server } from './api/mocks/server'
import { renderApp } from './test-utils'

test('forgot password: e-mail, then code and new password', async () => {
  const user = userEvent.setup()
  let confirmed: unknown = null
  server.use(
    http.post('*/api/auth/password-reset', () =>
      HttpResponse.json({ detail: 'If an account exists for this address, we have sent it a code.' }, { status: 202 }),
    ),
    http.post('*/api/auth/password-reset/confirm', async ({ request }) => {
      confirmed = await request.json()
      return new HttpResponse(null, { status: 204 })
    }),
  )
  renderApp('/login', { loggedIn: false })
  await user.click(await screen.findByRole('link', { name: 'Forgot password?' }))
  await user.type(screen.getByLabelText('E-mail'), 'mert@example.com')
  await user.click(screen.getByRole('button', { name: 'Send code' }))
  expect(await screen.findByText(/we have sent it a code/)).toBeInTheDocument()
  await user.type(screen.getByLabelText('Code from your e-mail'), '12a3456')
  await user.type(screen.getByLabelText('New password'), 'brand-new-pass')
  await user.click(screen.getByRole('button', { name: 'Set new password' }))
  await waitFor(() => expect(confirmed).toEqual({ email: 'mert@example.com', code: '123456', new_password: 'brand-new-pass' }))
  expect(await screen.findByText(/Your password has been changed/)).toBeInTheDocument()
})

test('changing the password needs the e-mailed code and keeps this session', async () => {
  const user = userEvent.setup()
  let sent: unknown = null
  server.use(
    http.post('*/api/me/codes', async ({ request }) => {
      sent = await request.json()
      return HttpResponse.json({ detail: 'We have sent a code to mert@example.com.' }, { status: 202 })
    }),
    http.post('*/api/me/password', () => HttpResponse.json({ access_token: 'new-token', token_type: 'bearer' })),
  )
  renderApp('/profile')
  await user.type(await screen.findByLabelText('Current password'), 'old-password')
  await user.type(screen.getByLabelText('New password'), 'new-password-1')
  await user.click(screen.getAllByRole('button', { name: 'Send code' })[0])
  expect(await screen.findByText(/We have sent a code/)).toBeInTheDocument()
  expect(sent).toEqual({ purpose: 'change_password' })
  await user.type(screen.getAllByLabelText('Code from your e-mail')[0], '654321')
  await user.click(screen.getByRole('button', { name: 'Change password' }))
  expect(await screen.findByText(/Password changed/)).toBeInTheDocument()
  expect(localStorage.getItem('taskrota.token')).toBe('new-token')
})

test('deleting the account logs out and shows a notice', async () => {
  const user = userEvent.setup()
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  let body: unknown = null
  server.use(
    http.post('*/api/me/delete', async ({ request }) => {
      body = await request.json()
      return new HttpResponse(null, { status: 204 })
    }),
  )
  renderApp('/profile')
  await screen.findByRole('heading', { name: 'Delete account' })
  await user.type(screen.getByLabelText('Password'), 'my-password')
  await user.type(screen.getAllByLabelText('Code from your e-mail')[1], '111222')
  await user.click(screen.getByRole('button', { name: 'Delete my account' }))
  expect(await screen.findByText('Your account has been deleted.')).toBeInTheDocument()
  expect(body).toEqual({ password: 'my-password', code: '111222' })
  expect(localStorage.getItem('taskrota.token')).toBeNull()
})
