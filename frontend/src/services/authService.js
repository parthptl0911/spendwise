import apiClient from '@/api/client'

const authService = {
  /**
   * Login with username and password
   * @returns { access_token, refresh_token, token_type }
   */
  login: async (username, password) => {
    const response = await apiClient.post('/auth/login', { username, password })
    return response.data
  },

  /**
   * Logout — invalidates refresh token server-side
   */
  logout: async () => {
    try {
      await apiClient.post('/auth/logout')
    } catch {
      // Ignore errors on logout
    }
  },

  /**
   * Refresh access token using refresh token
   * @returns { access_token, refresh_token, token_type }
   */
  refresh: async (refreshToken) => {
    const response = await apiClient.post('/auth/refresh', {
      refresh_token: refreshToken,
    })
    return response.data
  },

  /**
   * Get current authenticated user profile
   * @returns UserProfile
   */
  getMe: async () => {
    const response = await apiClient.get('/auth/me')
    return response.data
  },

  /**
   * Validate an invitation token and get prefilled details
   * @returns { email, temporary_username, role, expires_at }
   */
  validateInvitation: async (token) => {
    const response = await apiClient.get(`/auth/invitation/${token}`)
    return response.data
  },

  /**
   * Complete registration using invitation token
   * @param { token, username, password }
   */
  completeRegistration: async ({ token, username, password }) => {
    const response = await apiClient.post('/auth/complete-registration', {
      token,
      username,
      password,
    })
    return response.data
  },
}

export default authService
