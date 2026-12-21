import { expect, test } from '@playwright/test'

// FR-46: register -> create group -> create job -> complete job.
test('core flow: register, create a group and a job, complete it', async ({ page, isMobile }) => {
  const email = `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 7)}@example.com`
  const password = `pw-${Math.random().toString(36).slice(2)}`

  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible()
  await page.getByRole('link', { name: 'Register' }).click()
  await page.getByLabel('First name').fill('Elif')
  await page.getByLabel('Last name').fill('Kaya')
  await page.getByLabel('E-mail').fill(email)
  await page.getByLabel('Password', { exact: true }).fill(password)
  await page.getByLabel('Repeat password').fill(password)
  await page.getByRole('button', { name: 'Create account' }).click()

  await expect(page.getByRole('heading', { name: 'My jobs' })).toBeVisible()
  await page.getByRole('link', { name: 'Create a group' }).first().click()
  await page.getByLabel('Group name').fill('E2E Flat')
  await page.getByRole('button', { name: 'Create group' }).click()
  await expect(page.getByRole('heading', { name: 'E2E Flat' })).toBeVisible()
  await expect(page.getByText('Set up your group')).toBeVisible()

  // A one-time job for me, due later today
  await page.getByRole('button', { name: 'New job' }).click()
  const dialog = page.getByRole('dialog', { name: 'New job' })
  await dialog.getByLabel('Title').fill('Buy light bulbs')
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  await dialog.getByLabel('Due date').fill(`${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`)
  await dialog.getByLabel('Due time').fill('23:59')
  await dialog.getByLabel('Assign to').selectOption({ label: 'Elif Kaya' })
  await dialog.getByRole('button', { name: 'Save job' }).click()
  await expect(dialog).toBeHidden()

  // Complete it on My jobs
  if (isMobile) await page.getByRole('button', { name: 'Menu' }).click()
  await page.getByRole('link', { name: 'My jobs' }).click()
  await page.getByRole('checkbox', { name: 'Mark as done: Buy light bulbs' }).check()
  await expect(page.getByText(/^Done at/)).toBeVisible()
  await expect(page.getByText('done this month').locator('..')).toContainText('1')

  // It is in the history
  if (isMobile) await page.getByRole('button', { name: 'Menu' }).click()
  await page.getByRole('link', { name: 'History & stats' }).click()
  await expect(page.getByText('Buy light bulbs')).toBeVisible()
  await expect(page.getByText('on time', { exact: true })).toBeVisible()
})
