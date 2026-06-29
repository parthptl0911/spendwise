import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'
import { PageSpinner } from '@/components/ui/Spinner'

/**
 * Protects a route from unauthenticated users.
 * Optionally restricts to a specific role.
 *
 * @param {React.ReactNode} children
 * @param {'ADMIN'|'MANAGER'} requiredRole - If set, user must have this role (or higher)
 */
export function ProtectedRoute({ children, requiredRole }) {
  const { isAuthenticated, isLoading, user, isAdmin, isManager } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return <PageSpinner label="Authenticating..." />
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  // Role-based access check
  if (requiredRole === 'ADMIN' && !isAdmin()) {
    return <Navigate to="/dashboard" replace />
  }

  if (requiredRole === 'MANAGER' && !isManager()) {
    return <Navigate to="/dashboard" replace />
  }

  return children
}
