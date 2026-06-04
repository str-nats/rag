import api from './index'

export function getStats() {
  return api.get('/api/stats/')
}

export function getTodayStats() {
  return api.get('/api/stats/today/')
}
