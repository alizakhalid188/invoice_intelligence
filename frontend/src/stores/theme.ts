import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

export type ThemeMode = 'light' | 'dark'

const STORAGE_KEY = 'invoice-intelligence:theme'

function readStoredTheme(): ThemeMode | null {
  if (typeof window === 'undefined') return null

  try {
    const stored = window.localStorage.getItem(STORAGE_KEY)
    return stored === 'light' || stored === 'dark' ? stored : null
  } catch {
    return null
  }
}

function systemTheme(): ThemeMode {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light'

  return window.matchMedia('(prefers-color-scheme: dark)').matches
    ? 'dark'
    : 'light'
}

export function resolveInitialTheme(): ThemeMode {
  return readStoredTheme() ?? systemTheme()
}

export function applyTheme(mode: ThemeMode): void {
  if (typeof document === 'undefined') return

  document.documentElement.dataset.theme = mode
}

/**
 * Applies the persisted (or system) theme before Vue mounts so the first paint
 * already matches the selected theme.
 */
export function initializeTheme(): void {
  applyTheme(resolveInitialTheme())
}

export const useThemeStore = defineStore('theme', () => {
  const mode = ref<ThemeMode>(resolveInitialTheme())
  const isDark = computed(() => mode.value === 'dark')

  applyTheme(mode.value)

  function setMode(next: ThemeMode): void {
    mode.value = next
    applyTheme(next)

    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // Persisting the preference is best-effort (e.g. private browsing).
    }
  }

  function toggle(): void {
    setMode(mode.value === 'dark' ? 'light' : 'dark')
  }

  return {
    mode,
    isDark,
    setMode,
    toggle,
  }
})
