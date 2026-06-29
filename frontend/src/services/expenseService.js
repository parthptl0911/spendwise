import apiClient from '@/api/client'
import { buildQueryString } from '@/lib/utils'

const expenseService = {
  /**
   * Create a new expense
   */
  createExpense: async (data) => {
    const response = await apiClient.post('/expenses', data)
    return response.data
  },

  /**
   * Get paginated/filtered expenses
   * @param {Object} params - { category_id, start_date, end_date, status, tag, page, page_size, sort_by, sort_order }
   */
  getExpenses: async (params = {}) => {
    const query = buildQueryString(params)
    const response = await apiClient.get(`/expenses${query}`)
    return response.data
  },

  /**
   * Get a single expense by ID
   */
  getExpense: async (id) => {
    const response = await apiClient.get(`/expenses/${id}`)
    return response.data
  },

  /**
   * Update an expense by ID
   */
  updateExpense: async (id, data) => {
    const response = await apiClient.put(`/expenses/${id}`, data)
    return response.data
  },

  /**
   * Delete an expense by ID
   */
  deleteExpense: async (id) => {
    const response = await apiClient.delete(`/expenses/${id}`)
    return response.data
  },
}

export default expenseService
