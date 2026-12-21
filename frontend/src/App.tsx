import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'
import Layout from './components/Layout'
import { Loading } from './components/ui'
import { AuthProvider, useAuth } from './features/auth/AuthContext'
import { AppDataProvider } from './features/AppData'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import CalendarPage from './pages/CalendarPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import GroupPage from './pages/GroupPage'
import { AcceptInvitePage, CreateGroupPage, JoinGroupPage } from './pages/GroupSetupPages'
import HelpPage from './pages/HelpPage'
import HistoryPage from './pages/HistoryPage'
import MyJobsPage from './pages/MyJobsPage'
import ProfilePage from './pages/ProfilePage'
import SwapRequestsPage from './pages/SwapRequestsPage'

function RequireAuth() {
  const { user, ready } = useAuth()
  const loc = useLocation()
  if (!ready) return <div className="p-8"><Loading /></div>
  if (!user) return <Navigate to="/login" replace state={{ from: loc.pathname }} />
  return (
    <AppDataProvider>
      <Outlet />
    </AppDataProvider>
  )
}

function GuestOnly() {
  const { user, ready } = useAuth()
  if (!ready) return null
  return user ? <Navigate to="/" replace /> : <Outlet />
}

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<GuestOnly />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      </Route>
      <Route element={<RequireAuth />}>
        <Route element={<Layout />}>
          <Route index element={<MyJobsPage />} />
          <Route path="calendar" element={<CalendarPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="requests" element={<SwapRequestsPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="help" element={<HelpPage />} />
          <Route path="groups/new" element={<CreateGroupPage />} />
          <Route path="groups/join" element={<JoinGroupPage />} />
          <Route path="join/:code" element={<JoinGroupPage />} />
          <Route path="invite/:token" element={<AcceptInvitePage />} />
          <Route path="groups/:id" element={<GroupPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
