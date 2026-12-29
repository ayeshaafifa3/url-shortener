import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  headers: {
    Accept: 'application/json',
  },
  timeout: 10000,
})

export async function getUrls() {
  const response = await api.get('/api/urls', {
    params: { limit: 500 },
  })
  return response.data
}

export async function createUrl(payload) {
  return api.post('/api/urls', payload)
}

export async function deleteUrl(code) {
  return api.delete(`/api/urls/${encodeURIComponent(code)}`)
}

export async function getAnalytics(days = 7) {
  const response = await api.get('/api/analytics', {
    params: { days },
  })
  return response.data
}

export async function getUrlAnalytics(code, days = 7) {
  const response = await api.get(
    `/api/analytics/${encodeURIComponent(code)}`,
    { params: { days } },
  )
  return response.data
}
