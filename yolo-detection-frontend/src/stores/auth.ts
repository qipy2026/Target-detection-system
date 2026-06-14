import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api/auth'
import router from '@/router'
import type { User } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(null)
  const refreshToken = ref<string | null>(null)

  const isAuthenticated = computed(() => !!token.value)

  function init() {
    const savedToken = localStorage.getItem('access_token')
    const savedRefresh = localStorage.getItem('refresh_token')
    const savedUser = localStorage.getItem('user')

    if (savedToken && savedRefresh) {
      token.value = savedToken
      refreshToken.value = savedRefresh
      if (savedUser) {
        try {
          user.value = JSON.parse(savedUser)
        } catch {
          user.value = null
        }
      }
    }
  }

  async function login(username: string, password: string) {
    const response = await authApi.login(username, password)
    const data = response.data

    token.value = data.access
    refreshToken.value = data.refresh
    user.value = data.user

    localStorage.setItem('access_token', data.access)
    localStorage.setItem('refresh_token', data.refresh)
    localStorage.setItem('user', JSON.stringify(data.user))

    return data
  }

  async function register(username: string, password: string, email: string) {
    const response = await authApi.register(username, password, email)
    const data = response.data

    token.value = data.access
    refreshToken.value = data.refresh
    user.value = data.user

    localStorage.setItem('access_token', data.access)
    localStorage.setItem('refresh_token', data.refresh)
    localStorage.setItem('user', JSON.stringify(data.user))

    return data
  }

  function logout() {
    user.value = null
    token.value = null
    refreshToken.value = null

    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')

    router.push('/login')
  }

  async function refreshAccessToken() {
    if (!refreshToken.value) {
      logout()
      return null
    }

    try {
      const response = await authApi.refresh(refreshToken.value)
      const newToken = response.data.access
      token.value = newToken
      localStorage.setItem('access_token', newToken)
      return newToken
    } catch {
      logout()
      return null
    }
  }

  return {
    user,
    token,
    refreshToken,
    isAuthenticated,
    init,
    login,
    register,
    logout,
    refreshAccessToken,
  }
})
