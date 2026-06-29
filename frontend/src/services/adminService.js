import apiClient from '@/api/client'

const adminService = {
  /**
   * Create an invitation (ADMIN only)
   * @param {Object} data - { email, temporary_username, role }
   * @returns { id, invitation_link, expires_at, email, temporary_username, role, is_used }
   */
  createInvitation: async (data) => {
    const response = await apiClient.post('/admin/invitations', data)
    return response.data
  },

  /**
   * Get all invitations (ADMIN only)
   */
  getInvitations: async () => {
    const response = await apiClient.get('/admin/invitations')
    return response.data
  },
}

export default adminService
