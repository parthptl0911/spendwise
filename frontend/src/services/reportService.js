import apiClient from '@/api/client'
import { buildQueryString } from '@/lib/utils'

const reportService = {
  /**
   * Get report data (MANAGER/ADMIN only)
   * @param {Object} params - { username, category_id, start_date, end_date }
   * @returns { total_amount, total_count, by_category, by_user, by_month }
   */
  getReports: async (params = {}) => {
    const query = buildQueryString(params)
    const response = await apiClient.get(`/reports${query}`)
    return response.data
  },

  /**
   * Export report as CSV (MANAGER/ADMIN only)
   * Triggers browser download
   */
  exportCSV: async (params = {}) => {
    const query = buildQueryString(params)
    const response = await apiClient.get(`/reports/export${query}`, {
      responseType: 'blob',
    })

    // Create a download link and trigger it
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    const contentDisposition = response.headers['content-disposition']
    let filename = 'expenses_report.csv'
    if (contentDisposition) {
      const match = contentDisposition.match(/filename="?([^"]+)"?/)
      if (match) filename = match[1]
    }
    link.setAttribute('download', filename)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}

export default reportService
