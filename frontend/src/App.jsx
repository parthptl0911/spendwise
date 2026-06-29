import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AppLayout } from '@/components/layout/AppLayout'
import { ProtectedRoute } from '@/components/layout/ProtectedRoute'

// Auth pages
import LoginPage from '@/pages/auth/LoginPage'
import RegisterPage from '@/pages/auth/RegisterPage'

// App pages
import DashboardPage from '@/pages/dashboard/DashboardPage'
import ExpensesPage from '@/pages/expenses/ExpensesPage'
import AddExpensePage from '@/pages/expenses/AddExpensePage'
import EditExpensePage from '@/pages/expenses/EditExpensePage'
import ApprovalsPage from '@/pages/approvals/ApprovalsPage'
import ReportsPage from '@/pages/reports/ReportsPage'
import UsersPage from '@/pages/users/UsersPage'
import ProfilePage from '@/pages/profile/ProfilePage'
import SettingsPage from '@/pages/settings/SettingsPage'
import BudgetsPage from '@/pages/budgets/BudgetsPage'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Protected app routes */}
        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          {/* Redirect root to dashboard */}
          <Route index element={<Navigate to="/dashboard" replace />} />

          {/* Dashboard */}
          <Route path="/dashboard" element={<DashboardPage />} />

          {/* Expenses */}
          <Route path="/expenses" element={<ExpensesPage />} />
          <Route path="/expenses/add" element={<AddExpensePage />} />
          <Route path="/expenses/:id/edit" element={<EditExpensePage />} />

          {/* Approvals — Manager/Admin only */}
          <Route
            path="/approvals"
            element={
              <ProtectedRoute requiredRole="MANAGER">
                <ApprovalsPage />
              </ProtectedRoute>
            }
          />

          {/* Reports — Manager/Admin only */}
          <Route
            path="/reports"
            element={
              <ProtectedRoute requiredRole="MANAGER">
                <ReportsPage />
              </ProtectedRoute>
            }
          />

          {/* Users — Admin only */}
          <Route
            path="/users"
            element={
              <ProtectedRoute requiredRole="ADMIN">
                <UsersPage />
              </ProtectedRoute>
            }
          />

          {/* Budgets */}
          <Route path="/budgets" element={<BudgetsPage />} />

          {/* Profile & Settings */}
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/settings" element={<SettingsPage />} />

          {/* Catch-all — redirect to dashboard */}
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
