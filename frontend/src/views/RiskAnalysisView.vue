<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertTriangle,
  ArrowUpRight,
  Activity,
  BrainCircuit,
  ClipboardCheck,
  Loader2,
  RefreshCw,
  ShieldAlert,
  TrendingUp,
  Wallet,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import { fetchRiskAnalysis } from '../services/risk'
import type { RiskAnalysisResponse } from '../services/types'

const router = useRouter()
const auth = useAuthStore()

const analysis = ref<RiskAnalysisResponse | null>(null)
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

const distribution = computed(() => {
  const record = analysis.value

  if (!record) return []

  const total = Math.max(record.total_invoices, 1)

  return record.distribution.map((item) => ({
    ...item,
    tone: item.level.toLowerCase(),
    percent: Math.round((item.count / total) * 100),
  }))
})

const trendMax = computed(() => {
  const values = analysis.value?.trend ?? []

  return Math.max(...values.map((point) => point.average_risk_score), 1)
})

const trendBars = computed(() =>
  (analysis.value?.trend ?? []).map((point) => ({
    ...point,
    height: Math.round((point.average_risk_score / trendMax.value) * 100),
  })),
)

const stats = computed(() => {
  const record = analysis.value

  return [
    {
      label: 'Average risk score',
      value: `${Math.round(record?.average_risk_score ?? 0)}%`,
      note: `${numberFormatter.format(record?.scored_invoices ?? 0)} scored invoices`,
      tone: 'neutral',
      icon: BrainCircuit,
    },
    {
      label: 'High-risk invoices',
      value: numberFormatter.format(record?.high_risk_count ?? 0),
      note: `${numberFormatter.format(record?.medium_risk_count ?? 0)} medium risk`,
      tone: 'danger',
      icon: ShieldAlert,
    },
    {
      label: 'High-risk value',
      value: numberFormatter.format(record?.high_risk_amount ?? 0),
      note: `of ${numberFormatter.format(record?.total_amount ?? 0)} total`,
      tone: 'warning',
      icon: Wallet,
    },
    {
      label: 'Risk indicators raised',
      value: numberFormatter.format(
        (record?.indicators ?? []).reduce((sum, item) => sum + item.count, 0),
      ),
      note: 'Across all invoices',
      tone: 'success',
      icon: Activity,
    },
  ]
})

const topIndicator = computed(() => analysis.value?.indicators[0] ?? null)

async function loadAnalysis(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    analysis.value = await fetchRiskAnalysis()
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

function formatAmount(value: number): string {
  return numberFormatter.format(value)
}

function formatDate(value: string): string {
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

onMounted(loadAnalysis)
</script>

<template>
  <div class="risk-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">INVOICE INTELLIGENCE / RISK</span>
        <h1>Risk analysis</h1>
        <p>
          Understand how the model distributes risk across your invoices,
          vendors and recent months, and drill into the signals behind each
          score.
        </p>
      </div>
      <div class="head-actions">
        <button
          class="ghost-button"
          type="button"
          :disabled="loading"
          @click="loadAnalysis"
        >
          <RefreshCw :size="16" :class="{ spin: loading }" />
          Refresh
        </button>
        <button
          class="primary-button"
          type="button"
          @click="router.push('/dashboard/audit-reviews')"
        >
          <ClipboardCheck :size="17" />
          Review risky invoices
        </button>
      </div>
    </header>

    <div v-if="loading" class="state-card">
      <Loader2 :size="20" class="spin" />
      <span>Calculating risk analysis…</span>
    </div>

    <div v-else-if="error" class="state-card error">
      <AlertTriangle :size="20" />
      <span>{{ error }}</span>
      <button type="button" @click="loadAnalysis">
        <RefreshCw :size="16" />
        Retry
      </button>
    </div>

    <template v-else-if="analysis">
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

      <div v-if="analysis.total_invoices === 0" class="card empty-card">
        <div class="empty-icon"><ShieldAlert :size="22" /></div>
        <div>
          <strong>No invoices have been scored yet</strong>
          <p>
            Upload a CSV, Excel or PDF invoice file to populate the risk
            analysis.
          </p>
        </div>
        <button type="button" @click="router.push('/dashboard/upload')">
          Upload invoices
          <ArrowUpRight :size="16" />
        </button>
      </div>

      <template v-else>
        <div class="analytics-grid">
          <section class="card panel">
            <div class="panel-heading">
              <div>
                <h2>Risk distribution</h2>
                <p>How the model classified every scored invoice.</p>
              </div>
              <span class="panel-badge">
                {{ numberFormatter.format(analysis.total_invoices) }} invoices
              </span>
            </div>

            <div class="distribution-bar">
              <span
                v-for="item in distribution"
                :key="item.level"
                :class="`${item.tone}-bar`"
                :style="{ flex: Math.max(item.count, 0.01) }"
                :title="`${item.level}: ${item.count}`"
              ></span>
            </div>

            <div class="distribution-list">
              <div v-for="item in distribution" :key="item.level">
                <i class="dot" :class="`${item.tone}-dot`"></i>
                <span>{{ item.level }} risk</span>
                <strong>{{ numberFormatter.format(item.count) }}</strong>
                <small>{{ item.percent }}%</small>
              </div>
            </div>

            <div v-if="topIndicator" class="indicator-highlight">
              <TrendingUp :size="17" />
              <div>
                <strong>Most common indicator</strong>
                <p>
                  “{{ topIndicator.indicator }}” was raised on
                  {{ topIndicator.count }} invoice{{ topIndicator.count === 1 ? '' : 's' }}.
                </p>
              </div>
            </div>
          </section>

          <section class="card panel">
            <div class="panel-heading">
              <div>
                <h2>Six-month risk trend</h2>
                <p>Average model risk score per month.</p>
              </div>
              <span class="panel-badge">Average %</span>
            </div>

            <div class="trend-chart">
              <div v-for="point in trendBars" :key="point.month" class="trend-column">
                <div class="trend-track">
                  <div
                    class="trend-fill"
                    :class="{ elevated: point.average_risk_score >= 60 }"
                    :style="{ height: `${Math.max(point.height, 2)}%` }"
                    :title="`${point.average_risk_score}% average risk`"
                  ></div>
                </div>
                <strong>{{ Math.round(point.average_risk_score) }}%</strong>
                <span>{{ point.label }}</span>
                <small>{{ point.invoice_count }} inv.</small>
              </div>
            </div>
          </section>
        </div>

        <div class="details-grid">
          <section class="card panel">
            <div class="panel-heading">
              <div>
                <h2>Indicator breakdown</h2>
                <p>Signals the model and vendor checks raised.</p>
              </div>
            </div>

            <div v-if="analysis.indicators.length" class="indicator-list">
              <div
                v-for="(item, index) in analysis.indicators"
                :key="item.indicator"
                class="indicator-row"
              >
                <span class="indicator-rank">{{ index + 1 }}</span>
                <div class="indicator-info">
                  <strong>{{ item.indicator }}</strong>
                  <div class="indicator-meter">
                    <span
                      :style="{
                        width: `${Math.round(
                          (item.count /
                            Math.max(analysis.indicators[0]?.count ?? 1, 1)) *
                            100,
                        )}%`,
                      }"
                    ></span>
                  </div>
                </div>
                <span class="indicator-count">{{ item.count }}</span>
              </div>
            </div>
            <p v-else class="empty-text">
              No risk indicators have been raised for these invoices.
            </p>
          </section>

          <section class="card panel">
            <div class="panel-heading">
              <div>
                <h2>Vendors with the most risk</h2>
                <p>Ranked by high-risk invoices, then average risk score.</p>
              </div>
            </div>

            <div class="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Vendor</th>
                    <th class="right">Invoices</th>
                    <th class="right">High risk</th>
                    <th class="right">Avg. risk</th>
                    <th class="right">Value</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="analysis.vendors.length === 0">
                    <td colspan="5" class="empty-row">No vendor data yet.</td>
                  </tr>
                  <tr v-for="vendor in analysis.vendors" :key="vendor.vendor_name">
                    <td>
                      <strong class="vendor-name">{{ vendor.vendor_name }}</strong>
                    </td>
                    <td class="right">{{ vendor.invoice_count }}</td>
                    <td class="right">{{ vendor.high_risk_count }}</td>
                    <td class="right">
                      <span
                        class="risk-pill"
                        :class="vendor.average_risk_score >= 60 ? 'high' : vendor.average_risk_score >= 30 ? 'medium' : 'low'"
                      >
                        {{ Math.round(vendor.average_risk_score) }}%
                      </span>
                    </td>
                    <td class="right">{{ formatAmount(vendor.total_amount) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <section class="card panel">
          <div class="panel-heading">
            <div>
              <h2>Invoices with the highest risk</h2>
              <p>The model's strongest signals in your workspace.</p>
            </div>
            <button
              class="text-button"
              type="button"
              @click="router.push('/dashboard/invoices')"
            >
              All invoices
              <ArrowUpRight :size="15" />
            </button>
          </div>

          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Vendor</th>
                  <th>Date</th>
                  <th class="right">Amount</th>
                  <th class="right">Risk score</th>
                  <th>Indicators</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="invoice in analysis.top_invoices" :key="invoice.id">
                  <td><strong>{{ invoice.invoice_number }}</strong></td>
                  <td>{{ invoice.vendor_name }}</td>
                  <td>{{ formatDate(invoice.invoice_date) }}</td>
                  <td class="right">{{ formatAmount(invoice.amount) }}</td>
                  <td class="right">
                    <span class="risk-pill" :class="riskClass(invoice.risk_level)">
                      {{ riskPercent(invoice.risk_score) }}
                    </span>
                  </td>
                  <td>
                    <div v-if="invoice.risk_indicators?.length" class="chip-row">
                      <span
                        v-for="indicator in invoice.risk_indicators.slice(0, 3)"
                        :key="indicator"
                        class="indicator-chip"
                      >
                        {{ indicator }}
                      </span>
                      <span
                        v-if="invoice.risk_indicators.length > 3"
                        class="indicator-chip muted"
                      >
                        +{{ invoice.risk_indicators.length - 3 }}
                      </span>
                    </div>
                    <span v-else class="muted-cell">—</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </template>
  </div>
</template>

<style scoped>
.risk-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 640px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.card { border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.panel { padding: 20px; }
.primary-button, .ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border-radius: 8px; font-size: 13px; font-weight: 650; transition: 0.2s ease; }
.primary-button { border: 0; background: var(--accent); color: white; }
.primary-button:hover { background: var(--accent-hover); transform: translateY(-1px); }
.ghost-button { border: 1px solid var(--border-strong); background: transparent; color: var(--text-muted); }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); }
.ghost-button:disabled { opacity: 0.6; cursor: not-allowed; }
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
.analytics-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.details-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.panel-heading h2 { margin: 0 0 5px; font-size: 17px; letter-spacing: -0.4px; }
.panel-heading p { margin: 0; color: var(--text-muted); font-size: 12.5px; line-height: 1.55; }
.panel-badge { padding: 5px 9px; border-radius: 999px; background: var(--accent-soft-strong); color: var(--accent-soft-text); font-size: 10.5px; font-weight: 700; white-space: nowrap; }
.text-button { display: inline-flex; align-items: center; gap: 5px; padding: 0; border: 0; background: transparent; color: var(--accent-strong); font-size: 12px; font-weight: 650; }
.text-button:hover { color: var(--accent-deep); }
.distribution-bar { display: flex; gap: 3px; height: 14px; margin: 6px 0 16px; overflow: hidden; border-radius: 999px; background: var(--surface-tint); }
.distribution-bar span { display: block; min-width: 2px; }
.low-bar { background: var(--success); }
.medium-bar { background: var(--warning); }
.high-bar { background: var(--danger); }
.distribution-list { display: flex; flex-direction: column; gap: 11px; }
.distribution-list div { display: flex; align-items: center; gap: 9px; font-size: 12.5px; }
.distribution-list span { color: var(--text-muted); }
.distribution-list strong { margin-left: auto; font-size: 13px; }
.distribution-list small { width: 38px; color: var(--text-faint); text-align: right; }
.dot { width: 9px; height: 9px; border-radius: 50%; }
.low-dot { background: var(--success); }
.medium-dot { background: var(--warning); }
.high-dot { background: var(--danger); }
.indicator-highlight { display: flex; gap: 11px; margin-top: 18px; padding: 13px; border: 1px solid var(--warning-border); border-radius: 10px; background: var(--warning-soft); color: var(--warning-soft-text); }
.indicator-highlight strong { font-size: 12.5px; }
.indicator-highlight p { margin: 3px 0 0; color: var(--text-muted); font-size: 12px; line-height: 1.5; }
.trend-chart { display: flex; align-items: flex-end; gap: 10px; height: 230px; padding-top: 8px; }
.trend-column { display: flex; flex: 1; flex-direction: column; align-items: center; gap: 5px; height: 100%; min-width: 0; }
.trend-track { display: flex; flex: 1; align-items: flex-end; width: 100%; max-width: 42px; border-radius: 7px; background: var(--surface-sunken); overflow: hidden; }
.trend-fill { width: 100%; border-radius: 7px 7px 0 0; background: var(--warning); transition: height 0.3s; }
.trend-fill.elevated { background: var(--danger); }
.trend-column strong { font-size: 12px; }
.trend-column span { color: var(--text-subtle); font-size: 10.5px; white-space: nowrap; }
.trend-column small { color: var(--text-faint); font-size: 10px; }
.indicator-list { display: flex; flex-direction: column; gap: 12px; }
.indicator-row { display: flex; align-items: center; gap: 11px; }
.indicator-rank { display: grid; place-items: center; flex: 0 0 24px; height: 24px; border-radius: 7px; background: var(--accent-soft); color: var(--accent-strong); font-size: 10.5px; font-weight: 750; }
.indicator-info { display: flex; flex: 1; flex-direction: column; gap: 5px; min-width: 0; }
.indicator-info strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px; }
.indicator-meter { height: 6px; overflow: hidden; border-radius: 999px; background: var(--surface-tint); }
.indicator-meter span { display: block; height: 100%; border-radius: 999px; background: var(--warning); }
.indicator-count { width: 32px; color: var(--text-subtle); font-size: 12px; text-align: right; }
.table-scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; min-width: 620px; }
th { padding: 0 10px 10px; border-bottom: 1px solid var(--border); color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.9px; text-align: left; text-transform: uppercase; }
td { padding: 12px 10px; border-bottom: 1px solid var(--border-soft); font-size: 12.5px; vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }
tbody tr:hover td { background: var(--surface-sunken); }
.right { text-align: right; }
.vendor-name { font-size: 12.5px; }
.risk-pill { display: inline-flex; align-items: center; padding: 3px 8px; border-radius: 999px; font-size: 10.5px; font-weight: 700; }
.risk-pill.high { background: var(--danger-soft); color: var(--danger-soft-text); }
.risk-pill.medium { background: var(--warning-soft); color: var(--warning-soft-text); }
.risk-pill.low { background: var(--success-soft); color: var(--success-strong); }
.chip-row { display: flex; flex-wrap: wrap; gap: 5px; }
.indicator-chip { padding: 3px 7px; border-radius: 999px; background: var(--accent-soft); color: var(--accent-soft-text); font-size: 10px; font-weight: 650; white-space: nowrap; }
.indicator-chip.muted { background: var(--surface-tint); color: var(--text-subtle); }
.muted-cell { color: var(--text-faint); }
.empty-row { padding: 28px 10px; color: var(--text-faint); font-size: 13px; text-align: center; }
.empty-text { margin: 0; color: var(--text-faint); font-size: 12.5px; }
.empty-card { display: flex; align-items: center; gap: 16px; padding: 24px; }
.empty-icon { display: grid; place-items: center; flex: 0 0 48px; height: 48px; border-radius: 12px; background: var(--accent-soft); color: var(--accent-strong); }
.empty-card strong { font-size: 15px; }
.empty-card p { margin: 4px 0 0; color: var(--text-muted); font-size: 13px; }
.empty-card button { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; padding: 10px 14px; border: 0; border-radius: 8px; background: var(--accent); color: white; font-size: 12.5px; font-weight: 650; }
.state-card { display: flex; align-items: center; gap: 12px; padding: 22px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); color: var(--text-muted); font-size: 13px; }
.state-card.error { border-color: var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.state-card button { display: inline-flex; align-items: center; gap: 5px; margin-left: auto; padding: 6px 10px; border: 1px solid var(--danger-border); border-radius: 7px; background: transparent; color: inherit; font-size: 12px; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1160px) { .analytics-grid, .details-grid { grid-template-columns: 1fr; } .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .trend-chart { gap: 6px; }
  .empty-card { flex-wrap: wrap; }
  .empty-card button { margin-left: 0; }
}
</style>
