<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowUpRight,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Download,
  FileText,
  Loader2,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  Wallet,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import { fetchDashboardOverview } from '../services/dashboard'
import { fetchInvoices } from '../services/invoices'
import {
  downloadCsv,
  timestampedFilename,
  type ReportColumn,
} from '../services/report'
import type { DashboardOverview, Invoice } from '../services/types'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const PAGE_SIZE = 20

const invoices = ref<Invoice[]>([])
const total = ref(0)
const offset = ref(0)
const overview = ref<DashboardOverview | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)
const expandedId = ref<number | null>(null)

const search = ref(
  typeof route.query.search === 'string' ? route.query.search : '',
)
const statusFilter = ref('')
const riskFilter = ref('')

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
})

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const stats = computed(() => {
  const highRisk =
    overview.value?.risk_distribution.find((item) => item.level === 'High')
      ?.count ?? 0

  return [
    {
      label: 'Total invoices',
      value: numberFormatter.format(overview.value?.total_invoices ?? 0),
      note: 'Stored in this workspace',
      tone: 'neutral',
      icon: FileText,
    },
    {
      label: 'High risk',
      value: numberFormatter.format(highRisk),
      note: 'Model risk level',
      tone: 'danger',
      icon: ShieldAlert,
    },
    {
      label: 'Pending review',
      value: numberFormatter.format(overview.value?.pending_invoices ?? 0),
      note: 'Awaiting a decision',
      tone: 'warning',
      icon: AlertTriangle,
    },
    {
      label: 'Invoice value',
      value: numberFormatter.format(overview.value?.total_amount ?? 0),
      note: 'Total processed amount',
      tone: 'success',
      icon: Wallet,
    },
  ]
})

const pageStart = computed(() => (total.value === 0 ? 0 : offset.value + 1))

const pageEnd = computed(() => Math.min(offset.value + PAGE_SIZE, total.value))

const pageNumber = computed(() => Math.floor(offset.value / PAGE_SIZE) + 1)

const pageCount = computed(() =>
  Math.max(1, Math.ceil(total.value / PAGE_SIZE)),
)

const activeFilters = computed(
  () =>
    Boolean(search.value.trim()) ||
    Boolean(statusFilter.value) ||
    Boolean(riskFilter.value),
)

async function loadInvoices(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    const [list, dashboard] = await Promise.all([
      fetchInvoices({
        limit: PAGE_SIZE,
        offset: offset.value,
        status: statusFilter.value || undefined,
        risk_level: riskFilter.value || undefined,
        search: search.value.trim() || undefined,
      }),
      fetchDashboardOverview(),
    ])

    invoices.value = list.items
    total.value = list.total
    overview.value = dashboard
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

function syncSearchQuery(): void {
  const term = search.value.trim()

  if ((route.query.search ?? '') === term) return

  const query = { ...route.query }

  if (term) {
    query.search = term
  } else {
    delete query.search
  }

  router.replace({ query })
}

function applyFilters(): void {
  offset.value = 0
  syncSearchQuery()
  loadInvoices()
}

function clearFilters(): void {
  search.value = ''
  statusFilter.value = ''
  riskFilter.value = ''
  offset.value = 0
  syncSearchQuery()
  loadInvoices()
}

function goToPage(direction: -1 | 1): void {
  const next = offset.value + direction * PAGE_SIZE

  if (next < 0 || next >= total.value) return

  offset.value = next
  expandedId.value = null
  loadInvoices()
}

function toggleRow(invoice: Invoice): void {
  expandedId.value = expandedId.value === invoice.id ? null : invoice.id
}

function formatAmount(value: number): string {
  return numberFormatter.format(value)
}

function parseDate(value: string | null): Date | null {
  if (!value) return null

  const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value)

  return Number.isNaN(parsed.getTime()) ? null : parsed
}

function formatDate(value: string | null): string {
  const parsed = parseDate(value)

  return parsed ? dateFormatter.format(parsed) : '—'
}

function riskClass(level: string | null): string {
  const normalized = (level ?? '').toLowerCase()

  return normalized === 'high' || normalized === 'medium' ? normalized : 'low'
}

function statusLabel(status: string | null): string {
  if (!status) return '—'

  return status
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (character) => character.toUpperCase())
}

function riskPercent(invoice: Invoice): string {
  if (invoice.risk_score === null || invoice.risk_score === undefined) {
    return '—'
  }

  return `${Math.round(invoice.risk_score * 100)}%`
}

function modelLabel(model: string | null): string {
  if (!model) return 'Not scored'

  return model === 'naive_bayes'
    ? 'Gaussian Naive Bayes'
    : 'Logistic Regression'
}

function exportPage(): void {
  if (!invoices.value.length) return

  const columns: ReportColumn<Invoice>[] = [
    { label: 'Invoice number', value: (row) => row.invoice_number },
    { label: 'Vendor', value: (row) => row.vendor_name },
    { label: 'Invoice date', value: (row) => row.invoice_date },
    { label: 'Due date', value: (row) => row.due_date },
    { label: 'Amount', value: (row) => row.amount },
    { label: 'Tax', value: (row) => row.tax_amount },
    { label: 'Risk score', value: (row) => row.risk_score },
    { label: 'Risk level', value: (row) => row.risk_level },
    { label: 'Prediction', value: (row) => row.prediction },
    { label: 'Status', value: (row) => row.status },
    { label: 'Model', value: (row) => row.model_used },
    {
      label: 'Risk indicators',
      value: (row) => (row.risk_indicators ?? []).join('; '),
    },
  ]

  downloadCsv(
    timestampedFilename('invoices', 'csv'),
    columns,
    invoices.value,
  )
}

onMounted(loadInvoices)

// The header search navigates here with a ``?search=`` query. React to it
// even when the invoices view is already mounted.
watch(
  () => route.query.search,
  (value) => {
    const term = typeof value === 'string' ? value : ''

    if (term === search.value.trim()) return

    search.value = term
    offset.value = 0
    loadInvoices()
  },
)
</script>

<template>
  <div class="invoices-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">INVOICE INTELLIGENCE / LEDGER</span>
        <h1>All invoices</h1>
        <p>
          Search, filter and inspect every invoice in your workspace, including
          the model's risk score and the indicators behind it.
        </p>
      </div>
      <div class="head-actions">
        <button class="ghost-button" type="button" @click="exportPage">
          <Download :size="16" />
          Export page
        </button>
        <button
          class="primary-button"
          type="button"
          @click="router.push('/dashboard/upload')"
        >
          <Plus :size="17" />
          Upload invoices
        </button>
      </div>
    </header>

    <div v-if="error" class="alert error" role="alert">
      <AlertTriangle :size="18" />
      <span>{{ error }}</span>
      <button class="ghost-button small" type="button" @click="loadInvoices">
        Retry
      </button>
    </div>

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

    <section class="card list-card">
      <div class="section-heading">
        <div>
          <h2>Invoice records</h2>
          <p>
            {{ total }} invoice{{ total === 1 ? '' : 's' }}
            <template v-if="activeFilters"> matching the current filters</template>
          </p>
        </div>
        <span class="section-badge">{{ pageNumber }} / {{ pageCount }}</span>
      </div>

      <form class="toolbar" @submit.prevent="applyFilters">
        <label class="search-field">
          <Search :size="16" />
          <input
            v-model="search"
            type="search"
            placeholder="Search vendor or invoice number"
          />
        </label>
        <select v-model="statusFilter" class="filter-select" @change="applyFilters">
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
          <option value="flagged">Flagged</option>
        </select>
        <select v-model="riskFilter" class="filter-select" @change="applyFilters">
          <option value="">All risk levels</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
        <button class="ghost-button" type="submit">
          <Search :size="15" />
          Apply
        </button>
        <button
          v-if="activeFilters"
          class="ghost-button"
          type="button"
          @click="clearFilters"
        >
          Clear
        </button>
      </form>

      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th>Invoice</th>
              <th>Vendor</th>
              <th>Invoice date</th>
              <th>Due date</th>
              <th class="right">Amount</th>
              <th>Risk</th>
              <th>Status</th>
              <th class="right">Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="8" class="empty-row">
                <Loader2 :size="17" class="spin" />
                Loading invoices…
              </td>
            </tr>
            <tr v-else-if="invoices.length === 0">
              <td colspan="8" class="empty-row">
                <FileText :size="18" />
                No invoices match these filters.
              </td>
            </tr>
            <template v-for="invoice in invoices" :key="invoice.id">
              <tr class="invoice-row" @click="toggleRow(invoice)">
                <td>
                  <strong class="invoice-number">{{ invoice.invoice_number }}</strong>
                  <small v-if="invoice.is_duplicate" class="duplicate-tag">
                    Duplicate
                  </small>
                </td>
                <td>
                  <div class="vendor-cell">
                    <strong>{{ invoice.vendor_name }}</strong>
                    <small>
                      {{ invoice.vendor_registered ? 'Registered vendor' : 'Not in registry' }}
                    </small>
                  </div>
                </td>
                <td>{{ formatDate(invoice.invoice_date) }}</td>
                <td>{{ formatDate(invoice.due_date) }}</td>
                <td class="right amount">{{ formatAmount(invoice.amount) }}</td>
                <td>
                  <span class="risk-badge" :class="riskClass(invoice.risk_level)">
                    {{ invoice.risk_level ?? 'Unscored' }}
                    <template v-if="invoice.risk_score !== null">
                      · {{ riskPercent(invoice) }}
                    </template>
                  </span>
                </td>
                <td>
                  <span class="status-badge" :class="invoice.status">
                    {{ statusLabel(invoice.status) }}
                  </span>
                </td>
                <td class="right">
                  <button
                    class="icon-button"
                    type="button"
                    :aria-label="`Toggle details for ${invoice.invoice_number}`"
                  >
                    <ChevronDown
                      :size="17"
                      :class="{ rotated: expandedId === invoice.id }"
                    />
                  </button>
                </td>
              </tr>
              <tr v-if="expandedId === invoice.id" class="detail-row">
                <td colspan="8">
                  <div class="detail-grid">
                    <div>
                      <span class="detail-label">Model prediction</span>
                      <strong>{{ invoice.prediction ?? 'Not scored' }}</strong>
                      <small>{{ modelLabel(invoice.model_used) }}</small>
                    </div>
                    <div>
                      <span class="detail-label">Tax amount</span>
                      <strong>{{ formatAmount(invoice.tax_amount) }}</strong>
                      <small>Tax number: {{ invoice.tax_number ?? '—' }}</small>
                    </div>
                    <div>
                      <span class="detail-label">Vendor contact</span>
                      <strong>{{ invoice.vendor_email ?? '—' }}</strong>
                      <small>Created {{ formatDate(invoice.created_at) }}</small>
                    </div>
                    <div class="indicators">
                      <span class="detail-label">Risk indicators</span>
                      <div
                        v-if="invoice.risk_indicators?.length"
                        class="indicator-list"
                      >
                        <span
                          v-for="indicator in invoice.risk_indicators"
                          :key="indicator"
                          class="indicator-chip"
                        >
                          {{ indicator }}
                        </span>
                      </div>
                      <small v-else>No indicators were raised.</small>
                    </div>
                  </div>
                  <button
                    class="detail-link"
                    type="button"
                    @click.stop="router.push('/dashboard/audit-reviews')"
                  >
                    Open in audit reviews
                    <ArrowUpRight :size="14" />
                  </button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <div class="pagination">
        <span>Showing {{ pageStart }}–{{ pageEnd }} of {{ total }}</span>
        <div class="pagination-actions">
          <button
            class="ghost-button small"
            type="button"
            :disabled="offset === 0 || loading"
            @click="goToPage(-1)"
          >
            <ChevronLeft :size="15" />
            Previous
          </button>
          <button
            class="ghost-button small"
            type="button"
            :disabled="offset + PAGE_SIZE >= total || loading"
            @click="goToPage(1)"
          >
            Next
            <ChevronRight :size="15" />
          </button>
          <button
            class="ghost-button small"
            type="button"
            :disabled="loading"
            title="Refresh"
            @click="loadInvoices"
          >
            <RefreshCw :size="15" :class="{ spin: loading }" />
          </button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.invoices-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 640px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.card { border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.primary-button, .ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border-radius: 8px; font-size: 13px; font-weight: 650; transition: 0.2s ease; }
.primary-button { border: 0; background: var(--accent); color: white; }
.primary-button:hover:not(:disabled) { background: var(--accent-hover); transform: translateY(-1px); }
.ghost-button { border: 1px solid var(--border-strong); background: transparent; color: var(--text-muted); }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); }
.ghost-button:disabled { opacity: 0.55; cursor: not-allowed; }
.ghost-button.small { padding: 7px 10px; font-size: 12px; }
.alert { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-radius: 9px; font-size: 13px; }
.alert.error { border: 1px solid var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.alert .ghost-button { margin-left: auto; }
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
.list-card { padding: 20px; }
.section-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.section-heading h2 { margin: 0 0 5px; font-size: 17px; letter-spacing: -0.4px; }
.section-heading p { margin: 0; color: var(--text-muted); font-size: 12.5px; }
.section-badge { padding: 5px 9px; border-radius: 999px; background: var(--accent-soft-strong); color: var(--accent-soft-text); font-size: 10.5px; font-weight: 700; white-space: nowrap; }
.toolbar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.search-field { display: flex; align-items: center; flex: 1 1 220px; gap: 8px; padding: 9px 11px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-subtle); }
.search-field input { width: 100%; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 13px; }
.filter-select { padding: 9px 11px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-strong); font-size: 12.5px; outline: none; }
.table-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; min-width: 900px; }
th { padding: 0 12px 10px; border-bottom: 1px solid var(--border); color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.9px; text-align: left; text-transform: uppercase; }
td { padding: 13px 12px; border-bottom: 1px solid var(--border-soft); font-size: 13px; vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }
.invoice-row { cursor: pointer; }
.invoice-row:hover td { background: var(--surface-sunken); }
.right { text-align: right; }
.invoice-number { display: block; font-size: 13px; }
.duplicate-tag { display: inline-block; margin-top: 3px; padding: 2px 6px; border-radius: 999px; background: var(--danger-soft); color: var(--danger-soft-text); font-size: 10px; font-weight: 700; }
.vendor-cell { display: flex; flex-direction: column; gap: 3px; }
.vendor-cell strong { font-size: 13px; }
.vendor-cell small { color: var(--text-faint); font-size: 11px; }
.amount { font-weight: 650; }
.risk-badge { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; white-space: nowrap; }
.risk-badge.high { background: var(--danger-soft); color: var(--danger-soft-text); }
.risk-badge.medium { background: var(--warning-soft); color: var(--warning-soft-text); }
.risk-badge.low { background: var(--success-soft); color: var(--success-strong); }
.status-badge { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; background: var(--surface-tint); color: var(--text-muted); font-size: 11px; font-weight: 700; }
.status-badge.pending { background: var(--warning-soft); color: var(--warning-soft-text); }
.status-badge.approved { background: var(--success-soft); color: var(--success-strong); }
.status-badge.flagged { background: var(--accent-soft); color: var(--accent-strong); }
.status-badge.rejected { background: var(--danger-soft); color: var(--danger-soft-text); }
.icon-button { display: grid; place-items: center; padding: 6px; border: 1px solid transparent; border-radius: 6px; background: transparent; color: var(--text-subtle); transition: 0.15s; }
.icon-button:hover { border-color: var(--border-strong); background: var(--surface-hover); color: var(--text-strong); }
.icon-button svg { transition: transform 0.2s; }
.icon-button svg.rotated { transform: rotate(180deg); }
.empty-row { padding: 36px 12px; color: var(--text-faint); font-size: 13px; text-align: center; }
.empty-row svg { margin-right: 6px; vertical-align: -3px; }
.detail-row td { background: var(--surface-sunken); }
.detail-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 18px; padding: 6px 2px 10px; }
.detail-grid > div { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.detail-label { color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.9px; text-transform: uppercase; }
.detail-grid strong { font-size: 13px; }
.detail-grid small { color: var(--text-subtle); font-size: 11.5px; }
.indicators { grid-column: span 2; }
.indicator-list { display: flex; flex-wrap: wrap; gap: 6px; }
.indicator-chip { padding: 4px 8px; border-radius: 999px; background: var(--accent-soft); color: var(--accent-soft-text); font-size: 10.5px; font-weight: 650; }
.detail-link { display: inline-flex; align-items: center; gap: 5px; margin-top: 6px; padding: 0; border: 0; background: transparent; color: var(--accent-strong); font-size: 12px; font-weight: 650; }
.detail-link:hover { color: var(--accent-deep); }
.pagination { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border-soft); color: var(--text-subtle); font-size: 12px; }
.pagination-actions { display: flex; align-items: center; gap: 6px; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1050px) { .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .detail-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .toolbar { flex-direction: column; align-items: stretch; }
  .search-field { flex: 1 1 auto; }
  .pagination { flex-direction: column; align-items: flex-start; }
}
</style>
