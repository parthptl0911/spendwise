import apiClient from '@/api/client'

const userService = {
  /**
   * Get all users (ADMIN only)
   */
  listUsers: async () => {
    const response = await apiClient.get('/users')
    return response.data
  },

  /**
   * Get a user by ID (ADMIN only)
   */
  getUserById: async (id) => {
    const response = await apiClient.get(`/users/${id}`)
    return response.data
  },

  /**
   * Update a user by ID (ADMIN only)
   */
  updateUser: async (id, data) => {
    const response = await apiClient.put(`/users/${id}`, data)
    return response.data
  },

  /**
   * Delete a user by ID (ADMIN only)
   */
  deleteUser: async (id) => {
    const response = await apiClient.delete(`/users/${id}`)
    return response.data
  },

  /**
   * Get the current user's profile
   */
  getProfile: async () => {
    const response = await apiClient.get('/users/profile')
    return response.data
  },

  /**
   * Update the current user's profile
   */
  updateProfile: async (data) => {
    const response = await apiClient.put('/users/profile', data)
    return response.data
  },

  /**
   * Get the current user's login history
   */
  getLoginHistory: async () => {
    const response = await apiClient.get('/users/login-history')
    return response.data
  },
}

export default userService
