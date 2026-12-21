import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { server } from './api/mocks/server'

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))
afterEach(() => {
  server.resetHandlers()
  cleanup()
  localStorage.clear()
})
afterAll(() => server.close())
