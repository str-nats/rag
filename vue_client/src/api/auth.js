import api from './index'

export function login(data) {
  return api.post('/api/auth/login/', data)
}

export function getUserInfo() {
  return api.get('/api/auth/info/')
}

export function getUserList(params) {
  return api.get('/api/auth/users/', { params })
}

export function createUser(data) {
  return api.post('/api/auth/users/', data)
}

export function updateUser(id, data) {
  return api.put(`/api/auth/users/${id}/`, data)
}

export function deleteUser(id) {
  return api.delete(`/api/auth/users/${id}/`)
}
