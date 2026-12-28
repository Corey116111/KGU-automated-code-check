import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api/index' 

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const isInitialized = ref(false)

  const isAuthenticated = computed(() => Boolean(user.value))

  async function fetchUser() {
    try {
      const { data } = await api.get('/auth/me')
      user.value = data
    } catch {
      user.value = null
    } finally {
      isInitialized.value = true
    }
  }

  async function login(username, password) {
    const { data } = await api.post('/auth/login', {
      username,
      password,
    })
    user.value = data
  }

  async function logout() {
    await api.post('/auth/logout')
    user.value = null
  }

  return { user, isInitialized, isAuthenticated, fetchUser, logout, login }
})

