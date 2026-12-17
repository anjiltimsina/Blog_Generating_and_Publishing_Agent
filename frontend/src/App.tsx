import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AuthProvider } from './lib/auth'
import { LoginPage } from './pages/LoginPage'
import { NewRunPage } from './pages/NewRunPage'
import { RunPage } from './pages/RunPage'
import { RunsPage } from './pages/RunsPage'
import { AccountsPage } from './pages/AccountsPage'
import { WelcomePage } from './pages/WelcomePage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/welcome" element={<WelcomePage />} />
          <Route element={<Layout />}>
            <Route path="/" element={<RunsPage />} />
            <Route path="/new" element={<NewRunPage />} />
            <Route path="/runs/:runId" element={<RunPage />} />
            <Route path="/accounts" element={<AccountsPage />} />
            <Route path="/samples" element={<WelcomePage browse />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}