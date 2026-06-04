import api from './index'

export function chat(data) {
  return api.post('/ai/api/ai/chat', data)
}

export function getChatHistory(params) {
  return api.get('/api/chat/', { params })
}

export function saveChatHistory(data) {
  return api.post('/api/chat/create/', data)
}

export function deleteChatHistory(id) {
  return api.delete(`/api/chat/${id}/delete/`)
}
