<script setup lang="ts">
import {
  AlertTriangle,
  Building2,
  CalendarDays,
  Clock3,
  FileText,
  Gauge,
  Globe2,
  Hash,
  LogOut,
  Mail,
  MapPin,
  Phone,
  ReceiptText,
  RefreshCw,
  ShieldCheck,
  UserRound,
} from 'lucide-vue-next'
import { computed, onMounted, ref } from 'vue'

import { fetchDashboardOverview } from '../services/dashboard'
import type { DashboardOverview } from '../services/types'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

const overview = ref<DashboardOverview | null>(null)
const loading = ref(false)
const error = ref<string | null>(null)

const company = computed(() => auth.company)

const displayName = computed(
  () => company.value?.company_name?.trim() || 'Your company',
)

const statusLabel = computed(() => {
  const status = company.value?.status?.trim()
  return status ? status.charAt(0).toUpperCase() + status.slice(1) : 'Active'
})

const statusTone = computed(() => {
  const status = company.value?.status?.toLowerCase() ?? 'active'
  if (['active', 'approved', 'verified'].includes(status)) return 'success'
  if (['pending', 'onboarding', 'under_review'].includes(status)) return 'warning'
  if (['suspended', 'blocked', 'rejected'].includes(status)) return 'danger'
  return 'neutral'
})

const companyFacts = computed(() => [
  { label: 'Company name', value: displayName.value, icon: Building2 },
  { label: 'Registration number', value: company.value?.registration_number, icon: Hash },
  { label: 'Tax number', value: company.value?.tax_number, icon: ReceiptText },
  { label: 'Industry', value: company.value?.industry, icon: ShieldCheck },
  { label: 'Monthly invoice volume', value: company.value?.monthly_invoice_volume, icon: FileText },
  { label: 'Company ID', value: company.value ? `#${company.value.id}` : null, icon: UserRound },
])

const contactFacts = computed(() => [
  { label: 'Contact name', value: company.value?.contact_name, icon: UserRound },
  { label: 'Email address', value: company.value?.email, icon: Mail },
  { label: 'Phone number', value: company.value?.phone, icon: Phone },
  { label: 'Website', value: company.value?.website, icon: Globe2 },
  { label: 'Country', value: company.value?.country, icon: MapPin },
  { label: 'Address', value: company.value?.address, icon: MapPin },
])

const accountFacts = computed(() => [
  { label: 'Workspace status', value: statusLabel.value, icon: ShieldCheck },
  { label: 'Member since', value: formatDate(company.value?.onboarded_at), icon: CalendarDays },
  { label: 'Account created', value: formatDate(company.value?.created_at), icon: Clock3 },
  { label: 'Workspace slug', value: company.value?.slug, icon: Hash },
])

const numberFormatter = new Intl.NumberFormat(undefined)
const amountFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 0,
})

const stats = computed(() => {
  const data = overview.value
  return [
    {
      label: 'Total invoices',
      value: numberFormatter.format(data?.total_invoices ?? 0),
      note: `${amountFormatter.format(data?.total_amount ?? 0)} total value`,
      icon: FileText,
      tone: 'neutral',
    },
    {
      label: 'Pending review',
      value: numberFormatter.format(data?.pending_invoices ?? 0),
      note: 'Awaiting action',
      icon: Clock3,
      tone: 'warning',
    },
    {
      label: 'Overdue',
      value: numberFormatter.format(data?.overdue_invoices ?? 0),
      note: 'Past due date',
      icon: AlertTriangle,
      tone: 'danger',
    },
    {
      label: 'Average risk score',
      value: `${Math.round(data?.average_risk_score ?? 0)}`,
      note: 'Across scored invoices',
      icon: Gauge,
      tone: 'success',
    },
  ]
})

function formatDate(value: string | null | undefined): string | null {
  if (!value) return null

  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return value

  return parsed.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

async function loadProfile(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    const [refreshed, dashboard] = await Promise.all([
      auth.fetchCurrentCompany(),
      fetchDashboardOverview().catch(() => null),
    ])

    overview.value = dashboard

    if (!refreshed && !auth.isAuthenticated) {
      error.value = 'Your session has expired. Please sign in again.'
    }
  } catch {
    error.value = 'We could not load your profile information.'
  } finally {
    loading.value = false
  }
}

onMounted(loadProfile)
</script>

<template>
  <div class="profile-view">
    <div class="page-head">
      <div>
        <span class="eyebrow">ACCOUNT</span>
        <h1>Profile</h1>
        <p>Company and contact details associated with this workspace.</p>
      </div>
      <div class="head-actions">
        <button class="ghost-button" type="button" :disabled="loading" @click="loadProfile">
          <RefreshCw :size="15" :class="{ spin: loading }" />
          Refresh
        </button>
        <button class="ghost-button danger" type="button" @click="auth.logout()">
          <LogOut :size="15" />
          Sign out
        </button>
      </div>
    </div>

    <div v-if="error" class="alert error">
      <AlertTriangle :size="16" />
      <span>{{ error }}</span>
    </div>

    <section class="identity-card">
      <div class="identity-avatar">{{ auth.initials }}</div>
      <div class="identity-info">
        <div class="identity-title">
          <h2>{{ displayName }}</h2>
          <span class="status-badge" :class="statusTone">{{ statusLabel }}</span>
        </div>
        <p>{{ company?.industry || 'Industry not provided' }}</p>
        <div class="identity-meta">
          <span v-if="company?.email"><Mail :size="14" /> {{ company.email }}</span>
          <span v-if="company?.phone"><Phone :size="14" /> {{ company.phone }}</span>
          <span v-if="company?.website"><Globe2 :size="14" /> {{ company.website }}</span>
          <span v-if="company?.country"><MapPin :size="14" /> {{ company.country }}</span>
        </div>
      </div>
    </section>

    <div class="stats-grid">
      <article v-for="stat in stats" :key="stat.label" class="stat-card">
        <span class="stat-icon" :class="stat.tone">
          <component :is="stat.icon" :size="18" />
        </span>
        <div>
          <span class="stat-label">{{ stat.label }}</span>
          <strong class="stat-value">{{ stat.value }}</strong>
          <small>{{ stat.note }}</small>
        </div>
      </article>
    </div>

    <div class="detail-grid">
      <section class="card">
        <header class="card-heading">
          <div>
            <h3>Company details</h3>
            <p>Legal and billing information for this workspace.</p>
          </div>
          <Building2 :size="18" />
        </header>
        <dl class="fact-list">
          <div v-for="fact in companyFacts" :key="fact.label" class="fact-row">
            <dt>{{ fact.label }}</dt>
            <dd>{{ fact.value || 'Not provided' }}</dd>
          </div>
        </dl>
      </section>

      <section class="card">
        <header class="card-heading">
          <div>
            <h3>Contact details</h3>
            <p>How we reach your finance and audit team.</p>
          </div>
          <UserRound :size="18" />
        </header>
        <dl class="fact-list">
          <div v-for="fact in contactFacts" :key="fact.label" class="fact-row">
            <dt>{{ fact.label }}</dt>
            <dd>{{ fact.value || 'Not provided' }}</dd>
          </div>
        </dl>
      </section>

      <section class="card account-card">
        <header class="card-heading">
          <div>
            <h3>Account</h3>
            <p>Workspace identity and lifecycle.</p>
          </div>
          <ShieldCheck :size="18" />
        </header>
        <dl class="fact-list">
          <div v-for="fact in accountFacts" :key="fact.label" class="fact-row">
            <dt>{{ fact.label }}</dt>
            <dd>{{ fact.value || 'Not provided' }}</dd>
          </div>
        </dl>
      </section>
    </div>
  </div>
</template>

<style scoped>
.profile-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 640px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border: 1px solid var(--border-strong); border-radius: 8px; background: transparent; color: var(--text-muted); font-size: 13px; font-weight: 650; transition: .2s ease; }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); color: var(--text-strong); }
.ghost-button:disabled { opacity: 0.55; cursor: not-allowed; }
.ghost-button.danger { color: var(--danger-soft-text); border-color: var(--danger-border); }
.ghost-button.danger:hover { background: var(--danger-soft); color: var(--danger-soft-text); }
.alert { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-radius: 9px; font-size: 13px; }
.alert.error { border: 1px solid var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }

.identity-card { display: flex; align-items: center; gap: 20px; padding: 24px; border: 1px solid var(--border); border-radius: 16px; background: var(--surface); }
.identity-avatar { display: grid; flex: 0 0 72px; place-items: center; width: 72px; height: 72px; border-radius: 50%; background: var(--avatar-bg); color: var(--avatar-text); font-size: 23px; font-weight: 750; letter-spacing: -0.5px; }
.identity-info { display: flex; flex: 1; flex-direction: column; gap: 6px; min-width: 0; }
.identity-title { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.identity-title h2 { margin: 0; font-size: 22px; letter-spacing: -0.6px; }
.identity-info > p { margin: 0; color: var(--text-muted); font-size: 13px; }
.identity-meta { display: flex; flex-wrap: wrap; gap: 8px 18px; margin-top: 4px; color: var(--text-subtle); font-size: 12.5px; }
.identity-meta span { display: inline-flex; align-items: center; gap: 6px; }
.status-badge { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.status-badge.success { background: var(--success-soft); color: var(--success-soft-text); }
.status-badge.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.status-badge.danger { background: var(--danger-soft); color: var(--danger-soft-text); }
.status-badge.neutral { background: var(--surface-tint); color: var(--neutral-soft-text); }

.stats-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.stat-card { display: flex; align-items: flex-start; gap: 12px; padding: 17px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.stat-icon { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 10px; }
.stat-icon.neutral { background: var(--accent-soft); color: var(--accent-strong); }
.stat-icon.success { background: var(--success-soft); color: var(--success); }
.stat-icon.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.stat-icon.danger { background: var(--danger-soft); color: var(--danger-strong); }
.stat-card > div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.stat-label { color: var(--text-muted); font-size: 12.5px; }
.stat-value { font-size: 24px; letter-spacing: -0.8px; line-height: 1.2; }
.stat-card small { color: var(--text-faint); font-size: 11.5px; }

.detail-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; align-items: start; }
.card { padding: 20px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.card-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; padding-bottom: 14px; border-bottom: 1px solid var(--border-soft); color: var(--text-subtle); }
.card-heading h3 { margin: 0 0 4px; color: var(--text-strong); font-size: 15px; letter-spacing: -0.3px; }
.card-heading p { margin: 0; color: var(--text-muted); font-size: 12px; line-height: 1.5; }
.fact-list { display: flex; flex-direction: column; margin: 0; padding: 4px 0 0; }
.fact-row { display: flex; align-items: baseline; justify-content: space-between; gap: 16px; padding: 11px 0; border-bottom: 1px solid var(--border-soft); }
.fact-row:last-child { border-bottom: 0; padding-bottom: 0; }
.fact-row dt { flex: 0 0 auto; color: var(--text-muted); font-size: 12px; }
.fact-row dd { margin: 0; color: var(--text-strong); font-size: 12.5px; font-weight: 600; text-align: right; word-break: break-word; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 1100px) {
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .detail-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .account-card { grid-column: span 2; }
}
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .identity-card { flex-direction: column; align-items: flex-start; text-align: left; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .detail-grid { grid-template-columns: 1fr; }
  .account-card { grid-column: auto; }
  .fact-row { flex-direction: column; gap: 3px; }
  .fact-row dd { text-align: left; }
}
</style>
