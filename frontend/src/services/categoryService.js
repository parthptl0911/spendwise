import apiClient from '@/api/client'

const categoryService = {
  /**
   * Get all categories
   */
  getCategories: async () => {
    const response = await apiClient.get('/categories')
    return response.data
  },

  /**
   * Create a new category
   */
  createCategory: async (data) => {
    const response = await apiClient.post('/categories', data)
    return response.data
  },

  /**
   * Update a category by ID
   */
  updateCategory: async (id, data) => {
    const response = await apiClient.put(`/categories/${id}`, data)
    return response.data
  },

  /**
   * Delete a category by ID
   */
  deleteCategory: async (id) => {
    const response = await apiClient.delete(`/categories/${id}`)
    return response.data
  },
}

export default categoryService
