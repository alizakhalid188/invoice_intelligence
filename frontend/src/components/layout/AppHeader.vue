
<script setup lang="ts">
import { Bell, Search, ChevronRight, Moon, Sun } from 'lucide-vue-next'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const theme = useThemeStore()

const searchTerm = ref('')
const searchInput = ref<HTMLInputElement | null>(null)

function submitSearch(): void {
  const term = searchTerm.value.trim()

  if (!term) return

  router.push({ path: '/dashboard/invoices', query: { search: term } })
}

function focusSearch(): void {
  searchInput.value?.focus()
  searchInput.value?.select()
}

function handleShortcut(event: KeyboardEvent): void {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    focusSearch()
  }
}

onMounted(() => {
  window.addEventListener('keydown', handleShortcut)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleShortcut)
})

const pageTitle = computed(() => {
  const titles: Record<string, string> = {
    '/dashboard': 'Overview',
    '/dashboard/invoices': 'Invoices',
    '/dashboard/upload': 'Upload invoices',
    '/dashboard/risk-analysis': 'Risk analysis',
    '/dashboard/vendors': 'Vendors',
    '/dashboard/model-performance': 'Model performance',
    '/dashboard/audit-reviews': 'Audit reviews',
    '/dashboard/notifications': 'Notifications',
    '/dashboard/profile': 'Profile',
  }
  return titles[route.path] || 'Dashboard'
})
</script>

<template>
  <header class="app-header">
    <div class="breadcrumbs">
      <span>Workspace</span>
      <ChevronRight :size="14" />
      <strong>{{ pageTitle }}</strong>
    </div>

    <div class="header-actions">
      <form class="search-box" role="search" @submit.prevent="submitSearch">
        <Search :size="16" />
        <input
          ref="searchInput"
          v-model="searchTerm"
          type="search"
          aria-label="Search invoices by vendor or invoice number"
          placeholder="Search anything..."
        />
        <kbd>⌘ K</kbd>
      </form>
      <button
        class="theme-toggle"
        type="button"
        role="switch"
        aria-label="Dark theme"
        :aria-checked="theme.isDark"
        :title="theme.isDark ? 'Switch to light theme' : 'Switch to dark theme'"
        @click="theme.toggle()"
      >
        <Sun v-if="theme.isDark" :size="18" />
        <Moon v-else :size="18" />
      </button>
      <button
        class="notification-button"
        aria-label="Notifications"
        @click="router.push('/dashboard/notifications')"
      >
        <Bell :size="18" />
        <span></span>
      </button>
      <RouterLink
        to="/dashboard/profile"
        class="header-avatar"
        aria-label="Open profile"
        :title="auth.company?.email ?? ''"
      >
        {{ auth.initials }}
      </RouterLink>
    </div>
  </header>
</template>

<style scoped>
.app-header { display: flex; align-items: center; justify-content: space-between; min-height: 78px; padding: 0 34px; border-bottom: 1px solid var(--border); background: var(--bg-subtle); }
.breadcrumbs, .header-actions { display: flex; align-items: center; gap: 12px; }
.breadcrumbs { color: var(--text-subtle); font-size: 13px; }
.breadcrumbs strong { color: var(--text-strong); font-weight: 650; }
.header-actions { gap: 18px; }
.search-box { display: flex; align-items: center; gap: 9px; width: 268px; padding: 10px 12px; border: 1px solid var(--border-strong); border-radius: 8px; color: var(--text-subtle); background: var(--surface); }
.search-box input { width: 100%; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 13px; }
.search-box kbd { padding: 3px 6px; border: 1px solid var(--border); border-radius: 4px; font-size: 11px; white-space: nowrap; }
.notification-button, .theme-toggle { display: grid; place-items: center; width: 38px; height: 38px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-muted); transition: background-color .2s ease, border-color .2s ease, color .2s ease, transform .2s ease; }
.notification-button { position: relative; }
.notification-button:hover, .theme-toggle:hover { border-color: var(--accent-border); background: var(--surface-hover); color: var(--accent-strong); }
.theme-toggle:active { transform: scale(.94); }
.notification-button span { position: absolute; top: 7px; right: 7px; width: 6px; height: 6px; border-radius: 50%; background: var(--accent); }
.header-avatar { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: var(--avatar-bg); color: var(--avatar-text); font-size: 12px; font-weight: 750; transition: box-shadow .2s ease, transform .2s ease; }
.header-avatar:hover { box-shadow: 0 0 0 3px var(--ring); transform: translateY(-1px); }
@media (max-width: 600px) {
  .app-header { min-height: 62px; padding: 0 16px; }
  .search-box { width: 38px; padding: 9px; }
  .search-box input, .search-box kbd { display: none; }
  .header-actions { gap: 9px; }
  .theme-toggle, .notification-button { width: 34px; height: 34px; }
}
</style>
