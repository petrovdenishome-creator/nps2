import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const getProducts = () => api.get('/products').then(r => r.data)

export const getNPSHistory = (productId, period = '1m') =>
  api.get(`/nps/${productId}`, { params: { period } }).then(r => r.data)

export const getReviews = (productId, limit = 20) =>
  api.get(`/nps/${productId}/reviews`, { params: { limit } }).then(r => r.data)

export const getSummaries = (date) =>
  api.get('/summaries', { params: date ? { date } : {} }).then(r => r.data)

export const triggerSync = () => api.post('/sync').then(r => r.data)

export const triggerAnalysis = () => api.post('/analyze').then(r => r.data)

export const createMockData = () => api.post('/mock-data').then(r => r.data)
