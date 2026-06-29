import apiClient from '@/api/client'

const approvalService = {
  /**
   * Get all pending approvals (MANAGER/ADMIN only)
   * @returns Array of ApprovalResponse
   */
  getPendingApprovals: async () => {
    const response = await apiClient.get('/approvals')
    return response.data
  },

  /**
   * Process an approval (approve or reject)
   * @param {string|number} id - Approval ID
   * @param {Object} data - { status: 'APPROVED' | 'REJECTED', rejection_reason?: string }
   */
  processApproval: async (id, data) => {
    const response = await apiClient.put(`/approvals/${id}`, data)
    return response.data
  },
}

export default approvalService
