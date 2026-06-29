import { createContext, useState, useEffect, useCallback } from 'react'
import authService from '@/services/authService'
import { setTokens, clearTokens, getAccessToken, getRefreshToken } from '@/api/client'
import toast from 'react-hot-toast'

export const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isAuthenticated, setIsAuthenticated] = useState(false)

  // Restore session on mount
  useEffect(() => {
    const restoreSession = async () => {
      const accessToken = getAccessToken()
      if (!accessToken) {
        setIsLoading(false)
        return
      }
      try {
        const userData = await authService.getMe()
        setUser(userData)
        setIsAuthenticated(true)
      } catch {
        clearTokens()
        setIsAuthenticated(false)
        setUser(null)
      } finally {
        setIsLoading(false)
      }
    }

    restoreSession()
  }, [])

  /**
   * Login with username + password
   */
  const login = useCallback(async (username, password) => {
    const data = await authService.login(username, password)
    setTokens(data.access_token, data.refresh_token)

    const userData = await authService.getMe()
    setUser(userData)
    setIsAuthenticated(true)
    return userData
  }, [])

  /**
   * Logout — clear tokens and user state
   */
  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } catch {
      // ignore
    } finally {
      clearTokens()
      setUser(null)
      setIsAuthenticated(false)
    }
  }, [])

  /**
   * Refresh user data from API
   */
  const refreshUser = useCallback(async () => {
    try {
      const userData = await authService.getMe()
      setUser(userData)
      return userData
    } catch {
      toast.error('Failed to refresh user data.')
    }
  }, [])

  /**
   * Role helpers
   */
  const isAdmin = useCallback(() => {
    return user?.role === 'ADMIN'
  }, [user])

  const isManager = useCallback(() => {
    return user?.role === 'MANAGER' || user?.role === 'ADMIN'
  }, [user])

  const value = {
    user,
    isLoading,
    isAuthenticated,
    login,
    logout,
    refreshUser,
    isAdmin,
    isManager,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
