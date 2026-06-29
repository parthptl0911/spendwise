import axios from 'axios'
import toast from 'react-hot-toast'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

// Token storage keys
export const TOKEN_KEYS = {
  ACCESS: 'sw_access_token',
  REFRESH: 'sw_refresh_token',
}

export const getAccessToken = () => localStorage.getItem(TOKEN_KEYS.ACCESS)
export const getRefreshToken = () => localStorage.getItem(TOKEN_KEYS.REFRESH)
export const setTokens = (access, refresh) => {
  localStorage.setItem(TOKEN_KEYS.ACCESS, access)
  if (refresh) localStorage.setItem(TOKEN_KEYS.REFRESH, refresh)
}
export const clearTokens = () => {
  localStorage.removeItem(TOKEN_KEYS.ACCESS)
  localStorage.removeItem(TOKEN_KEYS.REFRESH)
}

// Create axios instance
const apiClient = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// Flag to prevent multiple refresh attempts simultaneously
let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

// Request interceptor — attach Bearer token
apiClient.interceptors.request.use(
  (config) => {
    const token = getAccessToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor — handle errors + token refresh
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    if (!error.response) {
      toast.error('Network error. Please check your connection.')
      return Promise.reject(error)
    }

    const { status, data } = error.response

    // Handle 401 — attempt token refresh
    if (status === 401 && !originalRequest._retry) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return apiClient(originalRequest)
          })
          .catch((err) => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      const refreshToken = getRefreshToken()

      if (!refreshToken) {
        isRefreshing = false
        clearTokens()
        window.location.href = '/login'
        return Promise.reject(error)
      }

      try {
        const response = await axios.post(`${BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        })
        const { access_token, refresh_token } = response.data
        setTokens(access_token, refresh_token)
        apiClient.defaults.headers.common.Authorization = `Bearer ${access_token}`
        processQueue(null, access_token)
        originalRequest.headers.Authorization = `Bearer ${access_token}`
        return apiClient(originalRequest)
      } catch (refreshError) {
        processQueue(refreshError, null)
        clearTokens()
        window.location.href = '/login'
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    // Handle other error codes with toast messages
    if (status === 403) {
      toast.error("You don't have permission to perform this action.")
    } else if (status === 404) {
      toast.error('Resource not found.')
    } else if (status === 422) {
      const detail = data?.detail
      if (Array.isArray(detail)) {
        const msg = detail.map((d) => d.msg).join(', ')
        toast.error(msg || 'Validation error.')
      } else if (typeof detail === 'string') {
        toast.error(detail)
      } else {
        toast.error('Validation error. Please check your input.')
      }
    } else if (status === 500) {
      toast.error('Server error. Please try again later.')
    } else if (status >= 400) {
      const message =
        data?.detail || data?.message || 'An error occurred. Please try again.'
      toast.error(typeof message === 'string' ? message : JSON.stringify(message))
    }

    return Promise.reject(error)
  }
)

export default apiClient
