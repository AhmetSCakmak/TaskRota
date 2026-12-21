import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { AppRoutes } from './App'
import { AuthProvider } from './features/auth/AuthContext'

/** Renders the whole app at a URL, logged in unless told otherwise. */
export function renderApp(url = '/', { loggedIn = true } = {}) {
  if (loggedIn) localStorage.setItem('taskrota.token', 'test-token')
  return render(
    <MemoryRouter initialEntries={[url]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>,
  )
}
