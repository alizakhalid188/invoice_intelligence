import axios from 'axios'

const TOKEN_KEY = 'ii.access_token'
const COMPANY_KEY = 'ii.company'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
})

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function getStoredCompany<T>(): T | null {
  const raw = localStorage.getItem(COMPANY_KEY)

  if (!raw) return null

  try {
    return JSON.parse(raw) as T
  } catch {
    localStorage.removeItem(COMPANY_KEY)
    return null
  }
}

export function setStoredCompany(company: unknown | null): void {
  if (company) {
    localStorage.setItem(COMPANY_KEY, JSON.stringify(company))
  } else {
    localStorage.removeItem(COMPANY_KEY)
  }
}

api.interceptors.request.use((config) => {
  const token = getStoredToken()

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

export function isUnauthorized(error: unknown): boolean {
  return axios.isAxiosError(error) && error.response?.status === 401
}

interface ApiErrorItem {
  msg?: string
}

export function apiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    if (typeof detail === 'string') {
      return detail
    }

    if (Array.isArray(detail)) {
      return detail
        .map((item: ApiErrorItem | string) =>
          typeof item === 'string' ? item : item.msg ?? 'Invalid value',
        )
        .join(', ')
    }

    if (error.response?.status === 401) {
      return 'Your session has expired. Please sign in again.'
    }

    if (error.response?.status === 503) {
      return 'The risk model is not trained yet. Run the training script and try again.'
    }

    return error.message || 'The request failed.'
  }

  return error instanceof Error ? error.message : 'Something went wrong.'
}
