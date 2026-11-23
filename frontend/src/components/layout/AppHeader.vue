
<script setup lang="ts">
import { Bell, Search, ChevronRight } from 'lucide-vue-next'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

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
      <label class="search-box">
        <Search :size="16" />
        <input type="search" placeholder="Search anything..." />
        <kbd>⌘ K</kbd>
      </label>
      <button
        class="notification-button"
        aria-label="Notifications"
        @click="router.push('/dashboard/notifications')"
      >
        <Bell :size="18" />
        <span></span>
      </button>
      <div class="header-avatar" :title="auth.company?.email ?? ''">{{ auth.initials }}</div>
    </div>
  </header>
</template>

<style scoped>
.app-header { display: flex; align-items: center; justify-content: space-between; min-height: 78px; padding: 0 34px; border-bottom: 1px solid #e5ddcf; background: #f8f4eb; }
.breadcrumbs, .header-actions { display: flex; align-items: center; gap: 12px; }
.breadcrumbs { color: #918b80; font-size: 13px; }
.breadcrumbs strong { color: var(--charcoal); font-weight: 650; }
.header-actions { gap: 18px; }
.search-box { display: flex; align-items: center; gap: 9px; width: 268px; padding: 10px 12px; border: 1px solid #e2d9ca; border-radius: 8px; color: #898378; background: #fcfaf5; }
.search-box input { width: 100%; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 13px; }
.search-box kbd { padding: 3px 6px; border: 1px solid #e5ddcf; border-radius: 4px; font-size: 11px; white-space: nowrap; }
.notification-button { position: relative; display: grid; place-items: center; width: 38px; height: 38px; border: 1px solid #e2d9ca; border-radius: 8px; background: #fcfaf5; color: #5e5a52; }
.notification-button span { position: absolute; top: 7px; right: 7px; width: 6px; height: 6px; border-radius: 50%; background: var(--orange); }
.header-avatar { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: #e6c7a9; color: #503722; font-size: 12px; font-weight: 750; }
@media (max-width: 600px) {
  .app-header { min-height: 62px; padding: 0 16px; }
  .search-box { width: 38px; padding: 9px; }
  .search-box input, .search-box kbd { display: none; }
  .header-actions { gap: 9px; }
}
</style>
