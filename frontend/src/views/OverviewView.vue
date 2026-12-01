<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowUpRight, ArrowRight, FileText, ShieldAlert, Clock,
  Wallet, Download, Plus, MoreHorizontal, RefreshCw,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { fetchDashboardOverview } from '../services/dashboard'
import { fetchInvoices } from '../services/invoices'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import {
  downloadCsv,
  timestampedFilename,
  type ReportColumn,
} from '../services/report'
import type { DashboardOverview, Invoice } from '../services/types'

const router = useRouter()
const auth = useAuthStore()

const overview = ref<DashboardOverview | null>(null)
const invoices = ref<Invoice[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
})

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const todayLabel = new Intl.DateTimeFormat(undefined, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
}).format(new Date()).toUpperCase()

const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
})

const firstName = computed(() => {
  const contact = auth.company?.contact_name?.trim()

  if (contact) return contact.split(/\s+/)[0]

  return auth.company?.company_name?.trim() || 'there'
})

async function loadDashboard(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    const [stats, list] = await Promise.all([
      fetchDashboardOverview(),
      fetchInvoices({ limit: 500 }),
    ])

    overview.value = stats
    invoices.value = list.items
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

onMounted(loadDashboard)

const riskCounts = computed<Record<string, number>>(() => {
  const counts: Record<string, number> = { Low: 0, Medium: 0, High: 0 }

  for (const item of overview.value?.risk_distribution ?? []) {
    counts[item.level] = item.count
  }

  return counts
})

const totalRisk = computed(() =>
  Object.values(riskCounts.value).reduce((sum, count) => sum + count, 0),
)

const highRiskCount = computed(() => riskCounts.value.High ?? 0)

const riskDistribution = computed(() => {
  const total = totalRisk.value || 1
  const levels = [
    { level: 'Low', tone: 'low' },
    { level: 'Medium', tone: 'medium' },
    { level: 'High', tone: 'high' },
  ]

  return levels.map(({ level, tone }) => {
    const count = riskCounts.value[level] ?? 0
    return { level, tone, count, percent: Math.round((count / total) * 100) }
  })
})

const stats = computed(() => {
  const total = overview.value?.total_invoices ?? 0
  const pending = overview.value?.pending_invoices ?? 0
  const overdue = overview.value?.overdue_invoices ?? 0
  const high = highRiskCount.value
  const amount = overview.value?.total_amount ?? 0
  const highPercent = total > 0 ? Math.round((high / total) * 100) : 0

  return [
    {
      label: 'Total invoices',
      value: numberFormatter.format(total),
      metric: `${numberFormatter.format(high)} high-risk`,
      note: 'Across workspace',
      tone: 'neutral-change',
      icon: FileText,
    },
    {
      label: 'Pending invoices',
      value: numberFormatter.format(pending),
      metric: `${numberFormatter.format(overdue)} overdue`,
      note: 'Awaiting action',
      tone: overdue > 0 ? 'danger-change' : 'positive-change',
      icon: Clock,
    },
    {
      label: 'High-risk invoices',
      value: numberFormatter.format(high),
      metric: `${highPercent}% of total`,
      note: 'Model risk level',
      tone: high > 0 ? 'danger-change' : 'positive-change',
      icon: ShieldAlert,
    },
    {
      label: 'Total invoice value',
      value: formatAmount(amount),
      metric: `${numberFormatter.format(total)} records`,
      note: 'Processed value',
      tone: 'positive-change',
      icon: Wallet,
    },
  ]
})

const weekdayOrder = [1, 2, 3, 4, 5, 6, 0]
const weekdayLabels: Record<number, string> = {
  0: 'Sun', 1: 'Mon', 2: 'Tue', 3: 'Wed', 4: 'Thu', 5: 'Fri', 6: 'Sat',
}

const activity = computed(() => {
  const counts = [0, 0, 0, 0, 0, 0, 0]

  for (const invoice of invoices.value) {
    const parsed = parseDate(invoice.invoice_date)

    if (parsed) {
      const day = parsed.getDay()
      counts[day] = (counts[day] ?? 0) + 1
    }
  }

  const max = Math.max(...counts, 1)

  return weekdayOrder.map((day) => ({
    day: weekdayLabels[day] ?? '',
    count: counts[day] ?? 0,
    height: Math.round(((counts[day] ?? 0) / max) * 100),
  }))
})

const recentInvoices = computed(() => invoices.value.slice(0, 5))

function parseDate(value: string | null): Date | null {
  if (!value) return null

  const normalized = value.length === 10 ? `${value}T00:00:00` : value
  const parsed = new Date(normalized)

  return Number.isNaN(parsed.getTime()) ? null : parsed
}

function formatDate(value: string | null): string {
  const parsed = parseDate(value)
  return parsed ? dateFormatter.format(parsed) : '—'
}

function formatAmount(value: number): string {
  return numberFormatter.format(value)
}

function riskClass(level: string | null): string {
  const normalized = (level ?? 'Low').toLowerCase()
  return normalized === 'high' || normalized === 'medium' ? normalized : 'low'
}

function statusLabel(status: string): string {
  if (!status) return '—'

  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

function exportReport(): void {
  if (!invoices.value.length) return

  const columns: ReportColumn<Invoice>[] = [
    { label: 'Invoice number', value: (invoice) => invoice.invoice_number },
    { label: 'Vendor', value: (invoice) => invoice.vendor_name },
    { label: 'Vendor email', value: (invoice) => invoice.vendor_email },
    { label: 'Tax number', value: (invoice) => invoice.tax_number },
    { label: 'Invoice date', value: (invoice) => invoice.invoice_date },
    { label: 'Due date', value: (invoice) => invoice.due_date },
    { label: 'Amount', value: (invoice) => invoice.amount },
    { label: 'Tax amount', value: (invoice) => invoice.tax_amount },
    { label: 'Status', value: (invoice) => statusLabel(invoice.status) },
    { label: 'Risk level', value: (invoice) => invoice.risk_level },
    {
      label: 'Risk score (%)',
      value: (invoice) =>
        Math.round((invoice.risk_score ?? 0) * 100),
    },
    { label: 'Prediction', value: (invoice) => invoice.prediction },
    {
      label: 'Risk indicators',
      value: (invoice) => (invoice.risk_indicators ?? []).join('; '),
    },
    { label: 'Model', value: (invoice) => invoice.model_used },
  ]

  downloadCsv(
    timestampedFilename('invoice-dashboard-report', 'csv'),
    columns,
    invoices.value,
  )
}
</script>

<template>
  <div class="overview">
    <div class="welcome-row">
      <div>
        <span class="page-eyebrow">{{ todayLabel }}</span>
        <h1>{{ greeting }}, {{ firstName }} <span>✳</span></h1>
        <p>Here's what's happening with your invoice activity.</p>
      </div>
      <div class="welcome-actions">
        <button
          class="export-button"
          :disabled="invoices.length === 0"
          @click="exportReport"
        >
          <Download :size="17" /> Export report
        </button>
        <button class="add-button" @click="router.push('/dashboard/upload')">
          <Plus :size="18" /> Upload invoices
        </button>
      </div>
    </div>

    <div v-if="loading" class="state-card">
      <RefreshCw :size="20" class="spin" />
      <span>Loading your dashboard…</span>
    </div>

    <div v-else-if="error" class="state-card error">
      <span>{{ error }}</span>
      <button type="button" @click="loadDashboard">
        <RefreshCw :size="16" /> Retry
      </button>
    </div>

    <template v-else>
      <div class="stats-grid">
        <article v-for="(stat, index) in stats" :key="stat.label" class="stat-card">
          <div class="stat-top">
            <span>{{ stat.label }}</span>
            <span class="stat-icon" :class="'stat-icon-' + index">
              <component :is="stat.icon" :size="20" />
            </span>
          </div>
          <strong class="stat-value">{{ stat.value }}</strong>
          <div class="stat-bottom">
            <span :class="stat.tone">{{ stat.metric }}</span>
            <span>{{ stat.note }}</span>
          </div>
        </article>
      </div>

      <section v-if="(overview?.total_invoices ?? 0) === 0" class="empty-card">
        <div class="banner-icon"><FileText :size="22" /></div>
        <div>
          <strong>No invoices yet</strong>
          <p>Upload a CSV, Excel or PDF file to score your first invoices with the trained model.</p>
        </div>
        <button type="button" @click="router.push('/dashboard/upload')">
          Upload invoices <ArrowRight :size="16" />
        </button>
      </section>

      <div class="analytics-grid">
        <section class="panel activity-panel">
          <div class="panel-heading">
            <div>
              <h2>Invoice activity</h2>
              <p>Weekday spread of the latest invoices</p>
            </div>
            <span class="panel-badge">
              {{ numberFormatter.format(invoices.length) }} invoices
            </span>
          </div>

          <div class="chart-summary">
            <strong>{{ formatAmount(overview?.total_amount ?? 0) }}</strong>
            <span>Total processed value</span>
            <small>{{ overview?.average_risk_score ?? 0 }}% average risk</small>
          </div>

          <div class="bar-chart">
            <div v-for="bar in activity" :key="bar.day" class="bar-column">
              <div class="bar-track">
                <div
                  class="bar-fill"
                  :style="{ height: bar.height + '%' }"
                  :title="`${bar.count} invoices`"
                ></div>
              </div>
              <span>{{ bar.day }}</span>
            </div>
          </div>
        </section>

        <section class="panel risk-panel">
          <div class="panel-heading">
            <div>
              <h2>Risk distribution</h2>
              <p>Invoices by model risk level</p>
            </div>
            <button class="more-button" aria-label="Risk levels">
              <MoreHorizontal :size="20" />
            </button>
          </div>

          <div class="risk-total">
            <strong>{{ numberFormatter.format(overview?.total_invoices ?? 0) }}</strong>
            <span>Total invoices</span>
          </div>

          <div class="distribution-bar">
            <span
              v-for="item in riskDistribution"
              :key="item.level"
              :class="item.tone + '-bar'"
              :style="{ flex: item.count }"
            ></span>
          </div>

          <div class="distribution-list">
            <div v-for="item in riskDistribution" :key="item.level">
              <i class="dot" :class="item.tone + '-dot'"></i>
              <span>{{ item.level }} risk</span>
              <strong>{{ numberFormatter.format(item.count) }}</strong>
              <small>{{ item.percent }}%</small>
            </div>
          </div>
        </section>
      </div>

      <section class="panel recent-panel">
        <div class="panel-heading recent-heading">
          <div>
            <h2>Recent invoices</h2>
            <p>Latest invoice records in your workspace</p>
          </div>
          <button class="view-all" @click="router.push('/dashboard/invoices')">
            View all invoices <ArrowRight :size="16" />
          </button>
        </div>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Invoice ID</th>
                <th>Vendor</th>
                <th>Date</th>
                <th>Amount</th>
                <th>Risk level</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="recentInvoices.length === 0">
                <td colspan="7" class="empty-row">
                  No invoices yet. Upload a file to get started.
                </td>
              </tr>
              <tr v-for="invoice in recentInvoices" :key="invoice.id">
                <td class="invoice-id">{{ invoice.invoice_number }}</td>
                <td class="vendor-name">{{ invoice.vendor_name }}</td>
                <td>{{ formatDate(invoice.invoice_date) }}</td>
                <td class="amount">{{ formatAmount(invoice.amount) }}</td>
                <td>
                  <span class="risk-badge" :class="riskClass(invoice.risk_level)">
                    {{ invoice.risk_level ?? 'Low' }}
                  </span>
                </td>
                <td><span class="status-text">{{ statusLabel(invoice.status) }}</span></td>
                <td>
                  <button class="row-more" aria-label="Invoice actions">
                    <MoreHorizontal :size="18" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-if="highRiskCount > 0" class="bottom-banner">
        <div class="banner-icon"><ShieldAlert :size="23" /></div>
        <div>
          <strong>
            {{ numberFormatter.format(highRiskCount) }}
            invoice{{ highRiskCount === 1 ? '' : 's' }}
            {{ highRiskCount === 1 ? 'requires' : 'require' }} attention
          </strong>
          <p>Review flagged records to help your finance team prioritize potential risks.</p>
        </div>
        <button @click="router.push('/dashboard/risk-analysis')">
          Review flagged invoices <ArrowUpRight :size="16" />
        </button>
      </section>

      <section v-else class="bottom-banner calm">
        <div class="banner-icon"><ShieldAlert :size="23" /></div>
        <div>
          <strong>No high-risk invoices right now</strong>
          <p>New uploads will be scored automatically against the trained model.</p>
        </div>
        <button @click="router.push('/dashboard/upload')">
          Upload invoices <ArrowUpRight :size="16" />
        </button>
      </section>
    </template>
  </div>
</template>

<style scoped>
.overview { display: flex; flex-direction: column; gap: 24px; }

.welcome-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 2px;
}

.page-eyebrow {
  color: var(--accent-strong);
  font-size: 12px;
  font-weight: 750;
  letter-spacing: 1.6px;
}

.welcome-row h1 {
  margin: 10px 0 8px;
  font-size: 36px;
  letter-spacing: -1.3px;
}

.welcome-row h1 span { color: var(--accent); }

.welcome-row p,
.panel-heading p {
  margin: 0;
  color: var(--text-muted);
  font-size: 14px;
  line-height: 1.5;
}

.welcome-actions { display: flex; gap: 10px; flex-wrap: wrap; }

.export-button,
.add-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  padding: 12px 17px;
  border-radius: 9px;
  font-size: 14px;
  font-weight: 650;
  transition: 0.2s ease;
}

.export-button {
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text-body);
}

.export-button:hover:not(:disabled) { background: var(--surface-hover); }

.export-button:disabled {
  color: var(--text-faint);
  cursor: not-allowed;
}

.add-button {
  border: 1px solid var(--accent);
  background: var(--accent);
  color: white;
}

.add-button:hover {
  background: var(--accent-hover);
  transform: translateY(-1px);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.stat-card,
.panel {
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface);
}

.stat-card { padding: 21px; }

.stat-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: var(--text-muted);
  font-size: 13.5px;
  font-weight: 550;
}

.stat-icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--accent-soft);
  color: var(--accent-strong);
}

.stat-icon-1 { background: var(--danger-soft); color: var(--danger); }
.stat-icon-2 { background: var(--warning-soft); color: var(--warning-strong); }
.stat-icon-3 { background: var(--success-soft); color: var(--success); }

.stat-value {
  display: block;
  margin: 18px 0 12px;
  font-size: 34px;
  letter-spacing: -1.2px;
  line-height: 1.15;
}

.stat-bottom {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12.5px;
}

.stat-bottom > span:last-child { color: var(--text-faint); }

.positive-change { color: var(--success); font-weight: 700; }
.neutral-change { color: var(--warning-strong); font-weight: 650; }
.danger-change { color: var(--danger); font-weight: 700; }

.analytics-grid {
  display: grid;
  grid-template-columns: 1.45fr 1fr;
  gap: 16px;
}

.panel { padding: 23px; min-width: 0; }

.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.panel-heading h2 {
  margin: 0 0 6px;
  font-size: 18px;
  letter-spacing: -0.4px;
}

.panel-badge {
  padding: 7px 12px;
  border: 1px solid var(--border);
  border-radius: 999px;
  color: var(--text-subtle);
  font-size: 12px;
  font-weight: 650;
  white-space: nowrap;
}

.chart-summary {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-top: 24px;
  flex-wrap: wrap;
}

.chart-summary strong { font-size: 31px; letter-spacing: -1.2px; }
.chart-summary span { color: var(--text-muted); font-size: 13px; }
.chart-summary small { color: var(--success); font-size: 12.5px; font-weight: 650; }

.bar-chart {
  display: flex;
  align-items: end;
  justify-content: space-around;
  height: 176px;
  gap: 16px;
  margin-top: 16px;
  border-bottom: 1px solid var(--border);
  background: repeating-linear-gradient(
    to bottom,
    transparent 0,
    transparent 43px,
    var(--border) 44px
  );
}

.bar-column {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: end;
  height: 100%;
  gap: 9px;
}

.bar-track {
  display: flex;
  align-items: end;
  width: min(38px, 72%);
  height: 142px;
}

.bar-fill {
  width: 100%;
  border-radius: 6px 6px 0 0;
  background: var(--accent);
  opacity: 0.85;
  transition: height 0.3s ease;
}

.bar-column:nth-child(even) .bar-fill { background: var(--accent-border); }
.bar-column span { color: var(--text-subtle); font-size: 12px; font-weight: 550; }

.risk-total {
  display: flex;
  align-items: baseline;
  gap: 9px;
  margin-top: 24px;
}

.risk-total strong { font-size: 33px; letter-spacing: -1px; }
.risk-total span { color: var(--text-muted); font-size: 13px; }

.distribution-bar {
  display: flex;
  height: 12px;
  gap: 3px;
  margin: 18px 0 20px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--surface-hover);
}

.distribution-bar span { display: block; min-width: 0; }
.low-bar { background: var(--success); }
.medium-bar { background: var(--warning); }
.high-bar { background: var(--danger); }

.distribution-list { display: flex; flex-direction: column; gap: 15px; }

.distribution-list div {
  display: grid;
  grid-template-columns: 10px 1fr auto 44px;
  align-items: center;
  gap: 10px;
  font-size: 13.5px;
}

.distribution-list span { color: var(--text-muted); }
.distribution-list strong { font-size: 13.5px; }
.distribution-list small { color: var(--text-subtle); text-align: right; font-size: 12.5px; }

.dot { width: 9px; height: 9px; border-radius: 50%; }
.low-dot { background: var(--success); }
.medium-dot { background: var(--warning); }
.high-dot { background: var(--danger); }

.more-button,
.row-more {
  display: grid;
  place-items: center;
  padding: 3px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--text-subtle);
}

.more-button:hover,
.row-more:hover { background: var(--surface-tint); color: var(--text-body); }

.recent-panel { padding: 23px 0 0; }
.recent-heading { padding: 0 23px 18px; }

.view-all {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 3px;
  border: 0;
  background: transparent;
  color: var(--accent-strong);
  font-size: 13px;
  font-weight: 700;
}

.table-scroll { overflow-x: auto; }

table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  text-align: left;
}

thead { background: var(--surface-tint); }

th {
  padding: 13px 17px;
  color: var(--text-subtle);
  font-size: 11.5px;
  font-weight: 750;
  letter-spacing: 0.7px;
  text-transform: uppercase;
}

td {
  padding: 15px 17px;
  border-top: 1px solid var(--border);
  color: var(--text-subtle);
  font-size: 13.5px;
}

.invoice-id { color: var(--accent-deep); font-weight: 700; }
.vendor-name,
.amount { color: var(--text-strong); font-weight: 650; }

.risk-badge {
  padding: 5px 9px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 700;
}

.risk-badge.high { background: var(--danger-soft); color: var(--danger-strong); }
.risk-badge.medium { background: var(--warning-soft); color: var(--warning-soft-text); }
.risk-badge.low { background: var(--success-soft); color: var(--success); }

.status-text { color: var(--text-subtle); }
.empty-row { padding: 32px 17px; color: var(--text-subtle); text-align: center; font-size: 13.5px; }

.bottom-banner,
.empty-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 18px 20px;
  border: 1px solid var(--accent-border);
  border-radius: 13px;
  background: var(--accent-soft);
}

.bottom-banner.calm,
.empty-card { border-color: var(--border); background: var(--surface-sunken); }

.banner-icon {
  display: grid;
  place-items: center;
  flex: 0 0 44px;
  height: 44px;
  border-radius: 11px;
  background: var(--accent-soft-strong);
  color: var(--accent-strong);
}

.empty-card .banner-icon { background: var(--neutral-soft); color: var(--text-muted); }

.bottom-banner div:nth-child(2),
.empty-card div:nth-child(2) { flex: 1; }

.bottom-banner strong,
.empty-card strong { font-size: 15px; }

.bottom-banner p,
.empty-card p {
  margin: 5px 0 0;
  color: var(--text-subtle);
  font-size: 13px;
  line-height: 1.5;
}

.bottom-banner button,
.empty-card button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 3px;
  border: 0;
  background: transparent;
  color: var(--accent-deep);
  font-size: 13px;
  font-weight: 700;
}

.state-card {
  display: grid;
  place-items: center;
  gap: 13px;
  padding: 56px 24px;
  border: 1px dashed var(--border-strong);
  border-radius: 14px;
  background: var(--surface);
  color: var(--text-muted);
  font-size: 14px;
  text-align: center;
}

.state-card.error {
  border-style: solid;
  border-color: var(--danger-border);
  background: var(--danger-soft-strong);
  color: var(--danger-soft-text);
}

.state-card button {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 10px 16px;
  border: 1px solid var(--accent);
  border-radius: 8px;
  background: var(--accent);
  color: white;
  font-size: 13px;
  font-weight: 650;
}

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

@media (max-width: 1050px) {
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .analytics-grid { grid-template-columns: 1fr; }
}

@media (max-width: 650px) {
  .welcome-row { align-items: flex-start; flex-direction: column; }
  .welcome-row h1 { font-size: 29px; }
  .welcome-actions { width: 100%; }
  .welcome-actions button { flex: 1; }
  .stats-grid { gap: 12px; }
  .stat-card { padding: 16px; }
  .stat-value { font-size: 28px; }
  .stat-bottom { flex-direction: column; }
  .panel { padding: 17px; }
  .recent-panel { padding: 17px 0 0; }
  .recent-heading { padding-inline: 17px; }
  .bottom-banner,
  .empty-card { align-items: flex-start; flex-wrap: wrap; }
  .bottom-banner button,
  .empty-card button { margin-left: 60px; }
}
</style>
