import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'

import {
  api,
  apiErrorMessage,
  getStoredCompany,
  getStoredToken,
  setStoredCompany,
  setStoredToken,
} from '../services/api'
import type {
  AuthResponse,
  Company,
  CompanyOnboardPayload,
} from '../services/types'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(getStoredToken())
  const company = ref<Company | null>(getStoredCompany<Company>())
  const loading = ref(false)
  const error = ref<string | null>(null)

  const isAuthenticated = computed(() => Boolean(token.value))

  const initials = computed(() => {
    const name = company.value?.company_name?.trim()

    if (!name) return 'AI'

    return name
      .split(/\s+/)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join('')
  })

  function persist(session: AuthResponse): void {
    token.value = session.access_token
    company.value = session.company
    setStoredToken(session.access_token)
    setStoredCompany(session.company)
  }

  function clearError(): void {
    error.value = null
  }

  async function login(email: string, password: string): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      const { data } = await api.post<AuthResponse>('/auth/login', {
        email,
        password,
      })
      persist(data)
      return true
    } catch (err) {
      error.value = apiErrorMessage(err)
      return false
    } finally {
      loading.value = false
    }
  }

  async function onboard(payload: CompanyOnboardPayload): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      const { data } = await api.post<AuthResponse>('/auth/onboard', payload)
      persist(data)
      return true
    } catch (err) {
      error.value = apiErrorMessage(err)
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchCurrentCompany(): Promise<boolean> {
    if (!token.value) return false

    try {
      const { data } = await api.get<Company>('/auth/me')
      company.value = data
      setStoredCompany(data)
      return true
    } catch (err) {
      if (axios.isAxiosError(err) && err.response?.status === 401) {
        logout()
      }

      return false
    }
  }

  function logout(): void {
    token.value = null
    company.value = null
    setStoredToken(null)
    setStoredCompany(null)
    clearError()
  }

  return {
    token,
    company,
    loading,
    error,
    isAuthenticated,
    initials,
    login,
    onboard,
    fetchCurrentCompany,
    logout,
    clearError,
  }
})
