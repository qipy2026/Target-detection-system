import request from './request'

export interface User {
  id: number
  username: string
  email: string
  profile: {
    avatar: string | null
    default_confidence: number
    default_iou: number
    default_model: string
    bio: string
  }
}

export const authApi = {
  login(username: string, password: string) {
    return request.post('/auth/login/', { username, password })
  },

  register(username: string, password: string, email: string) {
    return request.post('/auth/register/', { username, password, email })
  },

  refresh(refreshToken: string) {
    return request.post('/auth/refresh/', { refresh: refreshToken })
  },

  logout(refreshToken?: string) {
    return request.post('/auth/logout/', { refresh: refreshToken })
  },

  getProfile() {
    return request.get('/user/profile/')
  },

  updateProfile(data: FormData | Record<string, any>) {
    if (data instanceof FormData) {
      return request.put('/user/profile/', data, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    }
    return request.put('/user/profile/', data)
  },

  getUserInfo() {
    return request.get('/user/me/')
  },
}
