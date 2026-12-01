<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Flag,
  Loader2,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  X,
  XCircle,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import {
  fetchAuditQueue,
  recordAuditReview,
} from '../services/audit'
import type {
  AuditDecision,
  AuditQueueItem,
  AuditQueueResponse,
} from '../services/types'

type QueueTab = 'needs_review' | 'reviewed' | 'all'

const PAGE_SIZE = 20

const auth = useAuthStore()

const queue = ref<AuditQueueResponse | null>(null)
const items = ref<AuditQueueItem[]>([])
const loading = ref(true)
const error = ref<string | null>(null)
const notice = ref<string | null>(null)

const activeTab = ref<QueueTab>('needs_review')
const search = ref('')
const riskFilter = ref('')
const offset = ref(0)

const modalOpen = ref(false)
const activeItem = ref<AuditQueueItem | null>(null)
const decision = ref<AuditDecision>('approved')
const comments = ref('')
const saving = ref(false)
const formError = ref<string | null>(null)

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
})

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const stats = computed(() => {
  const record = queue.value?.stats

  return [
    {
      label: 'Needs review',
      value: record?.needs_review ?? 0,
      note: 'Risky invoices awaiting a verdict',
      tone: 'warning',
      icon: ClipboardCheck,
    },
    {
      label: 'High risk',
      value: record?.high_risk ?? 0,
      note: 'Model risk level High',
      tone: 'danger',
      icon: ShieldAlert,
    },
    {
      label: 'Reviewed',
      value: record?.reviewed ?? 0,
      note: 'Resolved decisions',
      tone: 'success',
      icon: ShieldCheck,
    },
    {
      label: 'Rejected',
      value: record?.rejected ?? 0,
      note: 'Fraud confirmed by a reviewer',
      tone: 'neutral',
      icon: XCircle,
    },
  ]
})

const tabs = computed(() => [
  {
    key: 'needs_review' as QueueTab,
    label: 'Needs review',
    count: queue.value?.stats.needs_review ?? 0,
  },
  {
    key: 'reviewed' as QueueTab,
    label: 'Reviewed',
    count: queue.value?.stats.reviewed ?? 0,
  },
  {
    key: 'all' as QueueTab,
    label: 'All risky invoices',
    count: queue.value?.stats.total ?? 0,
  },
])

const canSubmit = computed(() => Boolean(activeItem.value) && !saving.value)

async function loadQueue(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    const data = await fetchAuditQueue({
      status: activeTab.value,
      risk_level: riskFilter.value || undefined,
      search: search.value.trim() || undefined,
      limit: PAGE_SIZE,
      offset: offset.value,
    })

    queue.value = data
    items.value = data.items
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

function selectTab(tab: QueueTab): void {
  activeTab.value = tab
  offset.value = 0
  loadQueue()
}

function applyFilters(): void {
  offset.value = 0
  loadQueue()
}

function clearFilters(): void {
  search.value = ''
  riskFilter.value = ''
  offset.value = 0
  loadQueue()
}

function goToPage(direction: -1 | 1): void {
  const next = offset.value + direction * PAGE_SIZE

  if (next < 0 || next >= (queue.value?.total ?? 0)) return

  offset.value = next
  loadQueue()
}

function openReview(item: AuditQueueItem): void {
  activeItem.value = item
  decision.value = item.review?.decision ?? 'approved'
  comments.value = item.review?.comments ?? ''
  formError.value = null
  modalOpen.value = true
}

function closeReview(): void {
  modalOpen.value = false
  activeItem.value = null
  formError.value = null
}

async function submitReview(): Promise<void> {
  if (!activeItem.value) return

  saving.value = true
  formError.value = null

  try {
    await recordAuditReview({
      invoice_id: activeItem.value.invoice.id,
      decision: decision.value,
      comments: comments.value.trim() || null,
    })

    notice.value = `Decision saved for ${activeItem.value.invoice.invoice_number}.`
    closeReview()
    await loadQueue()

    window.setTimeout(() => {
      notice.value = null
    }, 4000)
  } catch (err) {
    if (isUnauthorized(err)) {
      auth.logout()
      return
    }

    formError.value = apiErrorMessage(err)
  } finally {
    saving.value = false
  }
}

function formatAmount(value: number): string {
  return numberFormatter.format(value)
}

function formatDate(value: string | null): string {
  if (!value) return '—'

  const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value)

  return Number.isNaN(parsed.getTime()) ? '—' : dateFormatter.format(parsed)
}

function riskClass(level: string | null): string {
  const normalized = (level ?? '').toLowerCase()

  return normalized === 'high' || normalized === 'medium' ? normalized : 'low'
}

function riskPercent(score: number | null): string {
  if (score === null || score === undefined) return '—'

  return `${Math.round(score * 100)}%`
}

function decisionLabel(value: string | null): string {
  if (!value) return 'Pending'

  return {
    approved: 'Approved',
    rejected: 'Rejected',
    flagged: 'Flagged',
  }[value] ?? value
}

function decisionTone(value: string | null): string {
  if (!value) return 'pending'

  return value
}

const decisionOptions: { value: AuditDecision; label: string; detail: string; icon: typeof CheckCircle2 }[] = [
  {
    value: 'approved',
    label: 'Approve invoice',
    detail: 'The invoice is legitimate. Counts as correct when the model said Normal.',
    icon: CheckCircle2,
  },
  {
    value: 'rejected',
    label: 'Reject invoice',
    detail: 'Fraud or a serious error is confirmed. Counts as correct when the model said Suspicious.',
    icon: XCircle,
  },
  {
    value: 'flagged',
    label: 'Flag for follow-up',
    detail: 'More information is needed. Excluded from model accuracy.',
    icon: Flag,
  },
]

onMounted(loadQueue)
</script>

<template>
  <div class="audit-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">INVOICE INTELLIGENCE / AUDIT</span>
        <h1>Audit reviews</h1>
        <p>
          Review the invoices the model considers risky, record a human
          decision and build a real ground-truth trail for model accuracy.
        </p>
      </div>
      <div class="head-actions">
        <button
          class="ghost-button"
          type="button"
          :disabled="loading"
          @click="loadQueue"
        >
          <RefreshCw :size="16" :class="{ spin: loading }" />
          Refresh
        </button>
      </div>
    </header>

    <div v-if="notice" class="alert success" role="status">
      <CheckCircle2 :size="18" />
      <span>{{ notice }}</span>
      <button class="alert-close" type="button" @click="notice = null">
        <X :size="15" />
      </button>
    </div>

    <div v-if="error" class="alert error" role="alert">
      <AlertTriangle :size="18" />
      <span>{{ error }}</span>
      <button class="ghost-button small" type="button" @click="loadQueue">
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
          <strong class="stat-value">{{ numberFormatter.format(stat.value) }}</strong>
          <small>{{ stat.note }}</small>
        </div>
      </article>
    </section>

    <section class="card list-card">
      <div class="tabs">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="tab"
          :class="{ active: activeTab === tab.key }"
          type="button"
          @click="selectTab(tab.key)"
        >
          {{ tab.label }}
          <span>{{ tab.count }}</span>
        </button>
      </div>

      <form class="toolbar" @submit.prevent="applyFilters">
        <label class="search-field">
          <Search :size="16" />
          <input
            v-model="search"
            type="search"
            placeholder="Search by vendor or invoice number"
          />
        </label>
        <select v-model="riskFilter" class="filter-select" @change="applyFilters">
          <option value="">All risk levels</option>
          <option value="High">High risk</option>
          <option value="Medium">Medium risk</option>
          <option value="Low">Low risk (vendor flagged)</option>
        </select>
        <button class="ghost-button" type="submit">
          <Search :size="15" />
          Apply
        </button>
        <button
          v-if="search || riskFilter"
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
              <th>Date</th>
              <th class="right">Amount</th>
              <th>Risk</th>
              <th>Model prediction</th>
              <th>Decision</th>
              <th class="right">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="8" class="empty-row">
                <Loader2 :size="17" class="spin" />
                Loading audit queue…
              </td>
            </tr>
            <tr v-else-if="items.length === 0">
              <td colspan="8" class="empty-row">
                <ShieldCheck v-if="activeTab === 'reviewed'" :size="18" />
                <ClipboardCheck v-else :size="18" />
                {{
                  activeTab === 'reviewed'
                    ? 'No audit decisions have been recorded yet.'
                    : 'Nothing to review here. Risky invoices will appear automatically.'
                }}
              </td>
            </tr>
            <tr v-for="item in items" :key="item.invoice.id">
              <td>
                <strong class="invoice-number">
                  {{ item.invoice.invoice_number }}
                </strong>
                <small class="invoice-status">
                  {{ item.invoice.status }}
                </small>
              </td>
              <td>
                <div class="vendor-cell">
                  <strong>{{ item.invoice.vendor_name }}</strong>
                  <small>
                    {{ item.invoice.vendor_registered ? 'Registered vendor' : 'Not in registry' }}
                  </small>
                </div>
              </td>
              <td>{{ formatDate(item.invoice.invoice_date) }}</td>
              <td class="right">{{ formatAmount(item.invoice.amount) }}</td>
              <td>
                <span class="risk-badge" :class="riskClass(item.invoice.risk_level)">
                  {{ item.invoice.risk_level ?? '—' }}
                  <template v-if="item.invoice.risk_score !== null">
                    · {{ riskPercent(item.invoice.risk_score) }}
                  </template>
                </span>
              </td>
              <td>
                <div class="prediction-cell">
                  <strong>{{ item.invoice.prediction ?? 'Not scored' }}</strong>
                  <small>
                    {{ (item.invoice.risk_indicators ?? []).slice(0, 2).join(' · ') || 'No indicators' }}
                  </small>
                </div>
              </td>
              <td>
                <span
                  class="decision-badge"
                  :class="decisionTone(item.review?.decision ?? null)"
                >
                  {{ decisionLabel(item.review?.decision ?? null) }}
                </span>
                <small v-if="item.review?.reviewed_at" class="reviewed-at">
                  {{ formatDate(item.review.reviewed_at) }}
                </small>
              </td>
              <td class="right">
                <button
                  class="ghost-button small"
                  type="button"
                  @click="openReview(item)"
                >
                  {{ item.review ? 'Update' : 'Review' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="pagination">
        <span>
          {{ items.length === 0 ? 0 : offset + 1 }}–{{ offset + items.length }}
          of {{ queue?.total ?? 0 }}
        </span>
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
            :disabled="offset + PAGE_SIZE >= (queue?.total ?? 0) || loading"
            @click="goToPage(1)"
          >
            Next
            <ChevronRight :size="15" />
          </button>
        </div>
      </div>
    </section>

    <div v-if="modalOpen && activeItem" class="modal-backdrop" @click.self="closeReview">
      <div class="modal" role="dialog" aria-modal="true">
        <header class="modal-head">
          <div>
            <span class="eyebrow">AUDIT DECISION</span>
            <h2>{{ activeItem.invoice.invoice_number }}</h2>
            <p>
              {{ activeItem.invoice.vendor_name }} ·
              {{ formatAmount(activeItem.invoice.amount) }} ·
              {{ formatDate(activeItem.invoice.invoice_date) }}
            </p>
          </div>
          <button class="modal-close" type="button" @click="closeReview">
            <X :size="18" />
          </button>
        </header>

        <div class="review-context">
          <div>
            <span>Model prediction</span>
            <strong>{{ activeItem.invoice.prediction ?? 'Not scored' }}</strong>
          </div>
          <div>
            <span>Risk level</span>
            <strong>{{ activeItem.invoice.risk_level ?? '—' }}</strong>
          </div>
          <div class="wide">
            <span>Risk indicators</span>
            <div v-if="activeItem.invoice.risk_indicators?.length" class="chip-row">
              <span
                v-for="indicator in activeItem.invoice.risk_indicators"
                :key="indicator"
                class="indicator-chip"
              >
                {{ indicator }}
              </span>
            </div>
            <small v-else>No indicators were raised.</small>
          </div>
        </div>

        <form class="review-form" @submit.prevent="submitReview">
          <div class="decision-options">
            <label
              v-for="option in decisionOptions"
              :key="option.value"
              class="decision-option"
              :class="{ selected: decision === option.value }"
            >
              <input v-model="decision" type="radio" :value="option.value" />
              <component :is="option.icon" :size="19" />
              <div>
                <strong>{{ option.label }}</strong>
                <p>{{ option.detail }}</p>
              </div>
            </label>
          </div>

          <label class="comments-field">
            <span>Reviewer notes (optional)</span>
            <textarea
              v-model="comments"
              rows="4"
              maxlength="2000"
              placeholder="Explain the decision so the audit trail is useful later."
            ></textarea>
          </label>

          <p v-if="formError" class="inline-error">{{ formError }}</p>

          <div class="modal-actions">
            <button class="ghost-button" type="button" @click="closeReview">
              Cancel
            </button>
            <button class="primary-button" type="submit" :disabled="!canSubmit">
              <Loader2 v-if="saving" :size="16" class="spin" />
              <CheckCircle2 v-else :size="16" />
              Save decision
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.audit-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 660px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.card { border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.primary-button, .ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border-radius: 8px; font-size: 13px; font-weight: 650; transition: 0.2s ease; }
.primary-button { border: 0; background: var(--accent); color: white; }
.primary-button:hover:not(:disabled) { background: var(--accent-hover); transform: translateY(-1px); }
.primary-button:disabled { opacity: 0.6; cursor: not-allowed; }
.ghost-button { border: 1px solid var(--border-strong); background: transparent; color: var(--text-muted); }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); }
.ghost-button:disabled { opacity: 0.5; cursor: not-allowed; }
.ghost-button.small { padding: 7px 10px; font-size: 12px; }
.alert { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-radius: 9px; font-size: 13px; }
.alert.success { border: 1px solid var(--success-border); background: var(--success-soft-strong); color: var(--success-soft-text); }
.alert.error { border: 1px solid var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.alert .ghost-button { margin-left: auto; }
.alert-close { display: grid; place-items: center; margin-left: auto; padding: 3px; border: 0; border-radius: 5px; background: transparent; color: inherit; }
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
.tabs { display: flex; gap: 6px; margin-bottom: 16px; border-bottom: 1px solid var(--border); }
.tab { display: inline-flex; align-items: center; gap: 7px; padding: 9px 4px 11px; margin-right: 18px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--text-subtle); font-size: 13px; font-weight: 650; }
.tab span { padding: 2px 7px; border-radius: 999px; background: var(--surface-tint); color: var(--text-subtle); font-size: 10.5px; }
.tab.active { border-bottom-color: var(--accent); color: var(--text-strong); }
.tab.active span { background: var(--accent-soft); color: var(--accent-strong); }
.toolbar { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }
.search-field { display: flex; align-items: center; flex: 1 1 240px; gap: 8px; padding: 9px 11px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-subtle); }
.search-field input { width: 100%; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 13px; }
.filter-select { padding: 9px 11px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-strong); font-size: 12.5px; outline: none; }
.table-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; min-width: 940px; }
th { padding: 0 12px 10px; border-bottom: 1px solid var(--border); color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.9px; text-align: left; text-transform: uppercase; }
td { padding: 13px 12px; border-bottom: 1px solid var(--border-soft); font-size: 13px; vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover td { background: var(--surface-sunken); }
.right { text-align: right; }
.invoice-number { display: block; font-size: 13px; }
.invoice-status { display: block; margin-top: 3px; color: var(--text-faint); font-size: 10.5px; text-transform: capitalize; }
.vendor-cell, .prediction-cell { display: flex; flex-direction: column; gap: 3px; }
.vendor-cell strong, .prediction-cell strong { font-size: 13px; }
.vendor-cell small, .prediction-cell small { color: var(--text-faint); font-size: 11px; max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.risk-badge { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; white-space: nowrap; }
.risk-badge.high { background: var(--danger-soft); color: var(--danger-soft-text); }
.risk-badge.medium { background: var(--warning-soft); color: var(--warning-soft-text); }
.risk-badge.low { background: var(--success-soft); color: var(--success-strong); }
.decision-badge { display: inline-flex; align-items: center; padding: 4px 9px; border-radius: 999px; background: var(--surface-tint); color: var(--text-muted); font-size: 11px; font-weight: 700; }
.decision-badge.approved { background: var(--success-soft); color: var(--success-strong); }
.decision-badge.rejected { background: var(--danger-soft); color: var(--danger-soft-text); }
.decision-badge.flagged { background: var(--accent-soft); color: var(--accent-strong); }
.reviewed-at { display: block; margin-top: 3px; color: var(--text-faint); font-size: 10.5px; }
.empty-row { padding: 36px 12px; color: var(--text-faint); font-size: 13px; text-align: center; }
.empty-row svg { margin-right: 6px; vertical-align: -3px; }
.pagination { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--border-soft); color: var(--text-subtle); font-size: 12px; }
.pagination-actions { display: flex; align-items: center; gap: 6px; }
.modal-backdrop { position: fixed; inset: 0; z-index: 60; display: grid; place-items: center; padding: 20px; background: var(--overlay); }
.modal { width: min(660px, 100%); max-height: calc(100vh - 40px); overflow-y: auto; padding: 24px; border-radius: 16px; background: var(--surface); box-shadow: 0 30px 80px var(--shadow-strong); }
.modal-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.modal-head h2 { margin: 6px 0 6px; font-size: 24px; letter-spacing: -0.9px; }
.modal-head p { margin: 0; color: var(--text-muted); font-size: 12.5px; }
.modal-close { display: grid; place-items: center; padding: 6px; border: 1px solid transparent; border-radius: 7px; background: transparent; color: var(--text-subtle); }
.modal-close:hover { border-color: var(--border-strong); background: var(--surface-hover); }
.review-context { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; padding: 14px; border-radius: 10px; background: var(--surface-sunken); }
.review-context > div { display: flex; flex-direction: column; gap: 4px; }
.review-context .wide { grid-column: 1 / -1; }
.review-context span { color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.8px; text-transform: uppercase; }
.review-context strong { font-size: 13px; }
.review-context small { color: var(--text-subtle); font-size: 11.5px; }
.chip-row { display: flex; flex-wrap: wrap; gap: 5px; }
.indicator-chip { padding: 3px 8px; border-radius: 999px; background: var(--accent-soft); color: var(--accent-soft-text); font-size: 10.5px; font-weight: 650; }
.review-form { display: flex; flex-direction: column; gap: 14px; margin-top: 16px; }
.decision-options { display: flex; flex-direction: column; gap: 8px; }
.decision-option { display: flex; align-items: flex-start; gap: 11px; padding: 12px 13px; border: 1px solid var(--border-strong); border-radius: 10px; background: var(--surface); color: var(--text-subtle); cursor: pointer; transition: 0.15s; }
.decision-option:hover { border-color: var(--border-strong); background: var(--surface-sunken); }
.decision-option.selected { border-color: var(--accent-border); background: var(--accent-soft); color: var(--accent-strong); box-shadow: 0 0 0 2px var(--ring); }
.decision-option input { position: absolute; opacity: 0; pointer-events: none; }
.decision-option div { display: flex; flex-direction: column; gap: 3px; }
.decision-option strong { color: var(--text-strong); font-size: 13px; }
.decision-option p { margin: 0; color: var(--text-subtle); font-size: 11.5px; line-height: 1.5; }
.comments-field { display: flex; flex-direction: column; gap: 6px; }
.comments-field span { color: var(--text-muted); font-size: 10.5px; font-weight: 700; letter-spacing: 0.3px; }
.comments-field textarea { width: 100%; padding: 10px 11px; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text-strong); font-size: 12.5px; outline: none; resize: vertical; }
.comments-field textarea:focus { border-color: var(--accent-border); box-shadow: 0 0 0 3px var(--ring); }
.inline-error { margin: 0; padding: 9px 11px; border: 1px solid var(--danger-border); border-radius: 7px; background: var(--danger-soft-strong); color: var(--danger-soft-text); font-size: 11.5px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 10px; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1050px) { .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .tabs { overflow-x: auto; }
  .tab { margin-right: 14px; white-space: nowrap; }
  .toolbar { flex-direction: column; align-items: stretch; }
  .pagination { flex-direction: column; align-items: flex-start; }
  .review-context { grid-template-columns: 1fr; }
}
</style>
