import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
api.interceptors.request.use(
  (config) => {
    console.log(`Making ${config.method?.toUpperCase()} request to ${config.url}`)
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    console.error('API Error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

export const routeApi = {
  // Optimize route for multiple stops
  optimizeRoute: async (stops) => {
    const response = await api.post('/api/route', { stops })
    return response.data
  },

  // Get recent routes
  getRoutes: async (page = 1, perPage = 20) => {
    const response = await api.get('/api/routes', {
      params: { page, per_page: perPage }
    })
    return response.data
  },

  // Get application metrics
  getMetrics: async () => {
    const response = await api.get('/api/metrics')
    return response.data
  },

  // Health check
  healthCheck: async () => {
    const response = await api.get('/api/health')
    return response.data
  }
}

export default api
