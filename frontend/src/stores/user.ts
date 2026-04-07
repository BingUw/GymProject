import { defineStore } from 'pinia'
import { ref } from 'vue'
import { userApi, authApi } from '@/api'
import router from '@/router'

interface UserInfo {
  id: number
  username: string
  email: string
  nickname: string
  avatar: string
  level: string
  height: number | null
  weight: number | null
  age: number | null
}

export const useUserStore = defineStore('user', () => {
  const userInfo = ref<UserInfo | null>(null)
  const token = ref(localStorage.getItem('token') || '')

  async function login(username: string, password: string) {
    const res: any = await authApi.login({ username, password })
    token.value = res.access_token
    localStorage.setItem('token', res.access_token)
    await fetchProfile()
    router.push('/dashboard')
  }

  async function register(data: { username: string; email: string; password: string; nickname?: string }) {
    await authApi.register(data)
    await login(data.username, data.password)
  }

  async function fetchProfile() {
    const res: any = await userApi.getProfile()
    userInfo.value = res
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    router.push('/login')
  }

  return { userInfo, token, login, register, fetchProfile, logout }
})
