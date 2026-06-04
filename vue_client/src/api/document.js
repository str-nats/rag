import api from './index'

export function getDocumentList(kbId, params) {
  return api.get(`/api/documents/${kbId}/`, { params })
}

export function uploadDocument(data) {
  return api.post('/api/documents/upload/', data, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
}

export function deleteDocument(id) {
  return api.delete(`/api/documents/${id}/delete/`)
}
