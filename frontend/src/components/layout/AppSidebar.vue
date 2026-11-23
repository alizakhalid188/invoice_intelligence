
<script setup lang="ts">
import {
  LayoutDashboard, FileText, Upload, ShieldAlert,
  Building2, BrainCircuit, ClipboardCheck, Bell, ChevronLeft, LogOut,
} from 'lucide-vue-next'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const displayName = computed(
  () => auth.company?.company_name?.trim() || 'Your company',
)
const roleLabel = computed(() => auth.company?.industry?.trim() || 'Company account')
const workspaceInitial = computed(
  () => auth.company?.company_name?.trim().charAt(0).toUpperCase() || 'C',
)

const navigation = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Invoices', path: '/dashboard/invoices', icon: FileText },
  { label: 'Upload invoices', path: '/dashboard/upload', icon: Upload },
  { label: 'Risk analysis', path: '/dashboard/risk-analysis', icon: ShieldAlert },
  { label: 'Vendors', path: '/dashboard/vendors', icon: Building2 },
  { label: 'Model performance', path: '/dashboard/model-performance', icon: BrainCircuit },
  { label: 'Audit reviews', path: '/dashboard/audit-reviews', icon: ClipboardCheck },
  { label: 'Notifications', path: '/dashboard/notifications', icon: Bell },
]

function isActive(path: string) {
  if (path === '/dashboard') return route.path === path
  return route.path.startsWith(path)
}
</script>

<template>
  <aside class="sidebar">
    <RouterLink to="/" class="sidebar-brand">
      <span class="brand-icon">I</span>
      <span>Invoice<span> Intelligence</span></span>
    </RouterLink>

    <div class="workspace">
      <span class="workspace-icon">{{ workspaceInitial }}</span>
      <div>
        <strong>{{ displayName }}</strong>
        <small>{{ auth.company?.email ?? 'Invoice intelligence' }}</small>
      </div>
      <ChevronLeft :size="15" class="workspace-arrow" />
    </div>

    <span class="nav-caption">WORKSPACE</span>
    <nav class="sidebar-nav">
      <button
        v-for="item in navigation"
        :key="item.path"
        class="nav-item"
        :class="{ active: isActive(item.path) }"
        @click="router.push(item.path)"
      >
        <component :is="item.icon" :size="18" :stroke-width="1.8" />
        <span>{{ item.label }}</span>
        <span v-if="item.path === '/dashboard/risk-analysis'" class="nav-count">!</span>
      </button>
    </nav>

    <div class="sidebar-bottom">
      <div class="help-card">
        <div class="help-icon">?</div>
        <strong>Need some help?</strong>
        <p>Explore the platform and its features.</p>
        <RouterLink to="/">Visit homepage <span>↗</span></RouterLink>
      </div>

      <div class="profile">
        <div class="avatar">{{ auth.initials }}</div>
        <div class="profile-info">
          <strong>{{ displayName }}</strong>
          <small>{{ roleLabel }}</small>
        </div>
        <button class="profile-menu" type="button" title="Sign out" @click="auth.logout()">
          <LogOut :size="15" />
        </button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  z-index: 20;
  display: flex;
  flex-direction: column;
  width: 258px;
  padding: 25px 17px 15px;
  background: var(--charcoal);
  color: #f4efe5;
}
.sidebar-brand { display: flex; align-items: center; gap: 11px; padding: 0 8px; font-size: 17px; font-weight: 750; letter-spacing: -.5px; }
.sidebar-brand > span:last-child span { font-weight: 400; color: #aaa49a; }
.brand-icon { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 9px; background: #34332d; color: var(--orange); font-size: 21px; }
.workspace { display: flex; align-items: center; gap: 10px; margin: 35px 0 32px; padding: 12px 10px; border: 1px solid #393831; border-radius: 9px; background: #24241f; }
.workspace-icon { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 7px; background: #e97836; color: white; font-size: 14px; font-weight: 700; }
.workspace div { display: flex; flex: 1; flex-direction: column; gap: 4px; }
.workspace strong { font-size: 13px; }
.workspace small { color: #a7a196; font-size: 11.5px; }
.workspace-arrow { color: #aaa49a; transform: rotate(-90deg); }
.nav-caption { padding: 0 10px; color: #8f8a80; font-size: 10.5px; font-weight: 700; letter-spacing: 1.6px; }
.sidebar-nav { display: flex; flex-direction: column; gap: 5px; margin-top: 13px; }
.nav-item { display: flex; align-items: center; gap: 12px; width: 100%; padding: 12px 11px; border: 0; border-radius: 8px; background: transparent; color: #bdb8ae; text-align: left; font-size: 14px; transition: .2s; }
.nav-item:hover { background: #292821; color: white; }
.nav-item.active { background: #3a3028; color: #f2a16f; }
.nav-count { display: grid; place-items: center; width: 19px; height: 19px; margin-left: auto; border-radius: 50%; background: #57372a; color: #f2a16f; font-size: 11px; font-weight: 700; }
.sidebar-bottom { margin-top: auto; }
.help-card { padding: 15px; border: 1px solid #393831; border-radius: 9px; background: #24241f; }
.help-icon { display: grid; place-items: center; width: 25px; height: 25px; margin-bottom: 11px; border-radius: 7px; background: #3b332a; color: #f2a16f; font-size: 13px; }
.help-card strong { font-size: 13px; }
.help-card p { color: #a7a196; font-size: 12px; line-height: 1.6; }
.help-card a { color: #f2a16f; font-size: 12px; font-weight: 600; }
.help-card a span { margin-left: 4px; }
.profile { display: flex; align-items: center; gap: 10px; margin-top: 16px; padding: 15px 4px 0; border-top: 1px solid #393831; }
.avatar { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: #e6c7a9; color: #503722; font-size: 12px; font-weight: 750; }
.profile-info { display: flex; flex: 1; flex-direction: column; gap: 4px; }
.profile-info strong { font-size: 13px; }
.profile-info small { color: #a7a196; font-size: 11.5px; }
.profile-menu { display: grid; place-items: center; padding: 5px; border: 0; border-radius: 6px; background: transparent; color: #99948a; }
.profile-menu:hover { background: #34332d; color: #f2a16f; }
@media (max-width: 760px) {
  .sidebar { position: static; width: 100%; padding: 15px; }
  .workspace, .nav-caption, .sidebar-bottom { display: none; }
  .sidebar-nav { flex-direction: row; overflow-x: auto; margin-top: 15px; }
  .nav-item { width: auto; flex: 0 0 auto; }
  .nav-item span { white-space: nowrap; }
}
</style>
