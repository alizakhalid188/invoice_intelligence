
<script setup lang="ts">
import {
  LayoutDashboard, FileText, Upload, ShieldAlert,
  Building2, BrainCircuit, ClipboardCheck, Bell, ChevronLeft, LogOut,
  UserRound,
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

const accountNavigation = [
  { label: 'Profile', path: '/dashboard/profile', icon: UserRound },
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

    <span class="nav-caption account-caption">ACCOUNT</span>
    <nav class="sidebar-nav account-nav">
      <button
        v-for="item in accountNavigation"
        :key="item.path"
        class="nav-item"
        :class="{ active: isActive(item.path) }"
        @click="router.push(item.path)"
      >
        <component :is="item.icon" :size="18" :stroke-width="1.8" />
        <span>{{ item.label }}</span>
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
        <RouterLink to="/dashboard/profile" class="profile-link" title="View profile">
          <div class="avatar">{{ auth.initials }}</div>
          <div class="profile-info">
            <strong>{{ displayName }}</strong>
            <small>{{ roleLabel }}</small>
          </div>
        </RouterLink>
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
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
}
.sidebar-brand { display: flex; align-items: center; gap: 11px; padding: 0 8px; font-size: 17px; font-weight: 750; letter-spacing: -.5px; }
.sidebar-brand > span:last-child span { font-weight: 400; color: var(--sidebar-faint); }
.brand-icon { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 9px; background: var(--sidebar-brand-icon); color: var(--sidebar-accent); font-size: 21px; }
.workspace { display: flex; align-items: center; gap: 10px; margin: 35px 0 32px; padding: 12px 10px; border: 1px solid var(--sidebar-border); border-radius: 9px; background: var(--sidebar-panel); }
.workspace-icon { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 7px; background: var(--sidebar-accent); color: white; font-size: 14px; font-weight: 700; }
.workspace div { display: flex; flex: 1; flex-direction: column; gap: 4px; }
.workspace strong { font-size: 13px; }
.workspace small { color: var(--sidebar-muted); font-size: 11.5px; }
.workspace-arrow { color: var(--sidebar-faint); transform: rotate(-90deg); }
.nav-caption { padding: 0 10px; color: var(--sidebar-faint); font-size: 10.5px; font-weight: 700; letter-spacing: 1.6px; }
.account-caption { display: block; margin-top: 22px; }
.sidebar-nav { display: flex; flex-direction: column; gap: 5px; margin-top: 13px; }
.account-nav { margin-top: 9px; }
.nav-item { display: flex; align-items: center; gap: 12px; width: 100%; padding: 12px 11px; border: 0; border-radius: 8px; background: transparent; color: var(--sidebar-nav); text-align: left; font-size: 14px; transition: .2s; }
.nav-item:hover { background: var(--sidebar-hover); color: white; }
.nav-item.active { background: var(--sidebar-active); color: var(--sidebar-accent); }
.nav-count { display: grid; place-items: center; width: 19px; height: 19px; margin-left: auto; border-radius: 50%; background: var(--sidebar-accent-soft); color: var(--sidebar-accent); font-size: 11px; font-weight: 700; }
.sidebar-bottom { margin-top: auto; }
.help-card { padding: 15px; border: 1px solid var(--sidebar-border); border-radius: 9px; background: var(--sidebar-panel); }
.help-icon { display: grid; place-items: center; width: 25px; height: 25px; margin-bottom: 11px; border-radius: 7px; background: var(--sidebar-active); color: var(--sidebar-accent); font-size: 13px; }
.help-card strong { font-size: 13px; }
.help-card p { color: var(--sidebar-muted); font-size: 12px; line-height: 1.6; }
.help-card a { color: var(--sidebar-accent); font-size: 12px; font-weight: 600; }
.help-card a span { margin-left: 4px; }
.profile { display: flex; align-items: center; gap: 8px; margin-top: 16px; padding: 15px 4px 0; border-top: 1px solid var(--sidebar-border); }
.profile-link { display: flex; flex: 1; align-items: center; gap: 10px; min-width: 0; padding: 4px; border-radius: 8px; transition: background-color .2s ease; }
.profile-link:hover { background: var(--sidebar-hover); }
.avatar { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: var(--sidebar-avatar-bg); color: var(--sidebar-avatar-text); font-size: 12px; font-weight: 750; }
.profile-info { display: flex; flex: 1; flex-direction: column; gap: 4px; }
.profile-info strong { font-size: 13px; }
.profile-info small { color: var(--sidebar-muted); font-size: 11.5px; }
.profile-menu { display: grid; place-items: center; padding: 5px; border: 0; border-radius: 6px; background: transparent; color: var(--sidebar-icon); }
.profile-menu:hover { background: var(--sidebar-brand-icon); color: var(--sidebar-accent); }
@media (max-width: 760px) {
  .sidebar { position: static; width: 100%; padding: 15px; }
  .workspace, .nav-caption, .sidebar-bottom { display: none; }
  .sidebar-nav { flex-direction: row; overflow-x: auto; margin-top: 15px; }
  .account-nav { margin-top: 5px; }
  .nav-item { width: auto; flex: 0 0 auto; }
  .nav-item span { white-space: nowrap; }
}
</style>
