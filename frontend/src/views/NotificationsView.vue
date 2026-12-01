<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import type { Component } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  BellOff,
  Check,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Cpu,
  Info,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Store,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import { fetchNotifications } from '../services/notifications'
import type {
  NotificationFeed,
  NotificationItem,
  NotificationSeverity,
} from '../services/types'

const READ_KEY = 'ii.read_notifications'

const router = useRouter()
const auth = useAuthStore()

const feed = ref<NotificationFeed | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
const activeFilter = ref<'all' | NotificationSeverity>('all')
const readIds = ref<string[]>([])

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

const iconsByType: Record<string, Component> = {
  risk: ShieldAlert,
  audit: ClipboardCheck,
  overdue: Clock,
  vendor: Store,
  duplicates: AlertTriangle,
  model: Cpu,
  system: Info,
}

const filters = computed(() => [
  { key: 'all' as const, label: 'All', count: feed.value?.total ?? 0 },
  {
    key: 'critical' as const,
    label: 'Critical',
    count: feed.value?.critical_count ?? 0,
  },
  {
    key: 'warning' as const,
    label: 'Warnings',
    count: feed.value?.warning_count ?? 0,
  },
  {
    key: 'success' as const,
    label: 'Resolved',
    count: feed.value?.success_count ?? 0,
  },
])

const visibleItems = computed(() => {
  const items = feed.value?.items ?? []

  if (activeFilter.value === 'all') return items

  return items.filter((item) => item.severity === activeFilter.value)
})

const unreadCount = computed(
  () =>
    (feed.value?.items ?? []).filter((item) => !readIds.value.includes(item.id))
      .length,
)

const stats = computed(() => {
  const record = feed.value

  return [
    {
      label: 'Critical alerts',
      value: record?.critical_count ?? 0,
      note: 'Need attention now',
      tone: 'danger',
      icon: ShieldAlert,
    },
    {
      label: 'Warnings',
      value: record?.warning_count ?? 0,
      note: 'Worth reviewing soon',
      tone: 'warning',
      icon: AlertTriangle,
    },
    {
      label: 'Resolved updates',
      value: record?.success_count ?? 0,
      note: 'Recent positive activity',
      tone: 'success',
      icon: CheckCircle2,
    },
    {
      label: 'Unread',
      value: unreadCount.value,
      note: 'Since you last checked',
      tone: 'neutral',
      icon: Bell,
    },
  ]
})

const generatedLabel = computed(() => {
  if (!feed.value) return ''

  const parsed = new Date(feed.value.generated_at)

  return Number.isNaN(parsed.getTime())
    ? ''
    : dateFormatter.format(parsed)
})

async function loadNotifications(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    feed.value = await fetchNotifications()
  } catch (err) {
    if (isUnauthorized(err)) {
      auth.logout()
      return
    }

    error.value = apiErrorMessage(err)
  } finally {
    loading.value = false
  }
}

function loadReadState(): void {
  try {
    const raw = localStorage.getItem(READ_KEY)
    const parsed = raw ? JSON.parse(raw) : []

    readIds.value = Array.isArray(parsed) ? parsed.filter((id) => typeof id === 'string') : []
  } catch {
    readIds.value = []
  }
}

function persistReadState(): void {
  localStorage.setItem(READ_KEY, JSON.stringify(readIds.value))
}

function markRead(item: NotificationItem): void {
  if (readIds.value.includes(item.id)) return

  readIds.value = [...readIds.value, item.id]
  persistReadState()
}

function markAllRead(): void {
  const ids = (feed.value?.items ?? []).map((item) => item.id)
  readIds.value = Array.from(new Set([...readIds.value, ...ids]))
  persistReadState()
}

function openItem(item: NotificationItem): void {
  markRead(item)

  if (item.action_path) {
    router.push(item.action_path)
  }
}

function severityLabel(value: NotificationSeverity): string {
  return {
    critical: 'Critical',
    warning: 'Warning',
    info: 'Info',
    success: 'Resolved',
  }[value]
}

function typeLabel(type: string): string {
  return type.charAt(0).toUpperCase() + type.slice(1)
}

function itemIcon(item: NotificationItem): Component {
  return iconsByType[item.type] ?? Bell
}

onMounted(() => {
  loadReadState()
  loadNotifications()
})
</script>

<template>
  <div class="notifications-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">INVOICE INTELLIGENCE / INBOX</span>
        <h1>Notifications</h1>
        <p>
          Live alerts generated from your invoices, vendor registry, audit
          decisions and model health.
        </p>
      </div>
      <div class="head-actions">
        <button
          class="ghost-button"
          type="button"
          :disabled="unreadCount === 0"
          @click="markAllRead"
        >
          <Check :size="16" />
          Mark all read
        </button>
        <button
          class="ghost-button"
          type="button"
          :disabled="loading"
          @click="loadNotifications"
        >
          <RefreshCw :size="16" :class="{ spin: loading }" />
          Refresh
        </button>
      </div>
    </header>

    <div v-if="loading" class="state-card">
      <Loader2 :size="20" class="spin" />
      <span>Loading notifications…</span>
    </div>

    <div v-else-if="error" class="state-card error">
      <AlertTriangle :size="20" />
      <span>{{ error }}</span>
      <button type="button" @click="loadNotifications">
        <RefreshCw :size="16" />
        Retry
      </button>
    </div>

    <template v-else-if="feed">
      <section class="stats-grid">
        <article v-for="stat in stats" :key="stat.label" class="card stat-card">
          <span class="stat-icon" :class="stat.tone">
            <component :is="stat.icon" :size="19" />
          </span>
          <div>
            <span class="stat-label">{{ stat.label }}</span>
            <strong class="stat-value">{{ stat.value }}</strong>
            <small>{{ stat.note }}</small>
          </div>
        </article>
      </section>

      <section class="card feed-card">
        <div class="feed-head">
          <div class="filters">
            <button
              v-for="filter in filters"
              :key="filter.key"
              class="filter-chip"
              :class="{ active: activeFilter === filter.key }"
              type="button"
              @click="activeFilter = filter.key"
            >
              {{ filter.label }}
              <span>{{ filter.count }}</span>
            </button>
          </div>
          <span v-if="generatedLabel" class="generated">
            Updated {{ generatedLabel }}
          </span>
        </div>

        <div v-if="visibleItems.length === 0" class="empty-card">
          <div class="empty-icon"><BellOff :size="22" /></div>
          <div>
            <strong>Nothing in this category</strong>
            <p>New alerts appear here automatically as your data changes.</p>
          </div>
        </div>

        <ul v-else class="notification-list">
          <li
            v-for="item in visibleItems"
            :key="item.id"
            class="notification-item"
            :class="[item.severity, { unread: !readIds.includes(item.id) }]"
          >
            <span class="item-icon">
              <component :is="itemIcon(item)" :size="18" />
            </span>

            <div class="item-body">
              <div class="item-top">
                <span class="severity" :class="item.severity">
                  {{ severityLabel(item.severity) }}
                </span>
                <span class="type-label">{{ typeLabel(item.type) }}</span>
                <span v-if="!readIds.includes(item.id)" class="unread-dot"></span>
              </div>
              <strong>{{ item.title }}</strong>
              <p>{{ item.message }}</p>
              <small v-if="item.created_at">
                {{ dateFormatter.format(new Date(item.created_at)) }}
              </small>
            </div>

            <div class="item-actions">
              <span v-if="item.count" class="count-badge">{{ item.count }}</span>
              <button
                v-if="item.action_path"
                class="item-link"
                type="button"
                @click="openItem(item)"
              >
                Open
                <ArrowRight :size="14" />
              </button>
              <button
                v-else-if="!readIds.includes(item.id)"
                class="item-link muted"
                type="button"
                @click="markRead(item)"
              >
                Mark read
                <Check :size="14" />
              </button>
            </div>
          </li>
        </ul>

        <div class="feed-foot">
          <span>
            {{ unreadCount }} unread notification{{ unreadCount === 1 ? '' : 's' }}
          </span>
          <span class="foot-note">
            Alerts are derived from live workspace data, not a static log.
          </span>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.notifications-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 640px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.card { border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border: 1px solid var(--border-strong); border-radius: 8px; background: transparent; color: var(--text-muted); font-size: 13px; font-weight: 650; transition: 0.2s ease; }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); }
.ghost-button:disabled { opacity: 0.5; cursor: not-allowed; }
.stats-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.stat-card { display: flex; align-items: flex-start; gap: 12px; padding: 17px; }
.stat-icon { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 10px; }
.stat-icon.neutral { background: var(--accent-soft); color: var(--accent-strong); }
.stat-icon.success { background: var(--success-soft); color: var(--success); }
.stat-icon.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.stat-icon.danger { background: var(--danger-soft); color: var(--danger-strong); }
.stat-card > div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.stat-label { color: var(--text-muted); font-size: 12.5px; }
.stat-value { font-size: 26px; letter-spacing: -0.8px; line-height: 1.2; }
.stat-card small { color: var(--text-faint); font-size: 11.5px; }
.feed-card { padding: 20px; }
.feed-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.filters { display: flex; flex-wrap: wrap; gap: 7px; }
.filter-chip { display: inline-flex; align-items: center; gap: 6px; padding: 7px 11px; border: 1px solid var(--border-strong); border-radius: 999px; background: var(--surface); color: var(--text-muted); font-size: 12px; font-weight: 650; }
.filter-chip span { padding: 1px 6px; border-radius: 999px; background: var(--surface-tint); color: var(--text-subtle); font-size: 10px; }
.filter-chip.active { border-color: var(--accent-border); background: var(--accent-soft); color: var(--accent-strong); }
.filter-chip.active span { background: var(--accent-soft); color: var(--accent-strong); }
.generated { color: var(--text-faint); font-size: 11px; white-space: nowrap; }
.notification-list { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; border: 1px solid var(--border); border-radius: 12px; overflow: hidden; }
.notification-item { display: flex; align-items: flex-start; gap: 13px; padding: 16px; border-bottom: 1px solid var(--border-soft); background: var(--surface); }
.notification-item:last-child { border-bottom: 0; }
.notification-item.unread { background: var(--surface); }
.notification-item.critical { box-shadow: inset 3px 0 0 var(--danger); }
.notification-item.warning { box-shadow: inset 3px 0 0 var(--warning); }
.notification-item.success { box-shadow: inset 3px 0 0 var(--success); }
.notification-item.info { box-shadow: inset 3px 0 0 var(--text-faint); }
.item-icon { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 10px; background: var(--surface-tint); color: var(--text-subtle); }
.notification-item.critical .item-icon { background: var(--danger-soft); color: var(--danger-soft-text); }
.notification-item.warning .item-icon { background: var(--warning-soft); color: var(--warning-soft-text); }
.notification-item.success .item-icon { background: var(--success-soft); color: var(--success-strong); }
.item-body { display: flex; flex: 1; flex-direction: column; gap: 4px; min-width: 0; }
.item-top { display: flex; align-items: center; gap: 8px; }
.severity { padding: 2px 7px; border-radius: 999px; font-size: 9.5px; font-weight: 750; letter-spacing: 0.6px; text-transform: uppercase; }
.severity.critical { background: var(--danger-soft); color: var(--danger-soft-text); }
.severity.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.severity.success { background: var(--success-soft); color: var(--success-strong); }
.severity.info { background: var(--surface-tint); color: var(--text-muted); }
.type-label { color: var(--text-faint); font-size: 10.5px; }
.unread-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); }
.item-body strong { font-size: 13.5px; }
.item-body p { margin: 0; color: var(--text-muted); font-size: 12.5px; line-height: 1.55; }
.item-body small { color: var(--text-faint); font-size: 10.5px; }
.item-actions { display: flex; align-items: center; gap: 10px; }
.count-badge { display: grid; place-items: center; min-width: 25px; height: 25px; padding: 0 7px; border-radius: 999px; background: var(--surface-tint); color: var(--text-muted); font-size: 11px; font-weight: 700; }
.item-link { display: inline-flex; align-items: center; gap: 5px; padding: 7px 10px; border: 1px solid var(--border-strong); border-radius: 7px; background: transparent; color: var(--text-muted); font-size: 11.5px; font-weight: 650; white-space: nowrap; }
.item-link:hover { background: var(--surface-hover); }
.item-link.muted { color: var(--text-faint); }
.empty-card { display: flex; align-items: center; gap: 15px; padding: 24px; border: 1px dashed var(--border-strong); border-radius: 12px; background: var(--surface); }
.empty-icon { display: grid; place-items: center; flex: 0 0 46px; height: 46px; border-radius: 12px; background: var(--surface-tint); color: var(--text-subtle); }
.empty-card strong { font-size: 14px; }
.empty-card p { margin: 4px 0 0; color: var(--text-muted); font-size: 12.5px; }
.feed-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 14px; color: var(--text-subtle); font-size: 11.5px; }
.foot-note { color: var(--text-faint); }
.state-card { display: flex; align-items: center; gap: 12px; padding: 22px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); color: var(--text-muted); font-size: 13px; }
.state-card.error { border-color: var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.state-card button { display: inline-flex; align-items: center; gap: 5px; margin-left: auto; padding: 6px 10px; border: 1px solid var(--danger-border); border-radius: 7px; background: transparent; color: inherit; font-size: 12px; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1050px) { .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .feed-head { flex-direction: column; align-items: flex-start; }
  .notification-item { flex-wrap: wrap; }
  .item-actions { width: 100%; justify-content: flex-end; }
  .feed-foot { flex-direction: column; align-items: flex-start; }
}
</style>
