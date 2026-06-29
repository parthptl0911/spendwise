import apiClient from '@/api/client'

const budgetService = {
  /**
   * Get all budgets
   */
  getBudgets: async () => {
    const response = await apiClient.get('/budgets')
    return response.data
  },

  /**
   * Create a new budget
   */
  createBudget: async (data) => {
    const response = await apiClient.post('/budgets', data)
    return response.data
  },

  /**
   * Admin: create or update a budget for another user
   */
  createBudgetForUser: async (data) => {
    const response = await apiClient.post('/admin/budgets', data)
    return response.data
  },

  /**
   * Request a budget increase
   */
  requestBudgetIncrease: async (data) => {
    const response = await apiClient.post('/budgets/requests', data)
    return response.data
  },

  /**
   * Review a pending request
   */
  reviewBudgetRequest: async (requestId, data) => {
    const response = await apiClient.post(`/budgets/requests/${requestId}/review`, data)
    return response.data
  },
}

export default budgetService
