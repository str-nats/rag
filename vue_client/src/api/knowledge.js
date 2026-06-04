import api from './index'

export function getKnowledgeList(params) {
  return api.get('/api/knowledge/', { params })
}

export function createKnowledge(data) {
  return api.post('/api/knowledge/', data)
}

export function getKnowledgeDetail(id) {
  return api.get(`/api/knowledge/${id}/`)
}

export function updateKnowledge(id, data) {
  return api.put(`/api/knowledge/${id}/`, data)
}

export function deleteKnowledge(id) {
  return api.delete(`/api/knowledge/${id}/`)
}
