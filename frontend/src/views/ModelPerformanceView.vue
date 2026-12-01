<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Activity,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  ClipboardCheck,
  Gauge,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Target,
  Users,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import { apiErrorMessage, isUnauthorized } from '../services/api'
import { fetchModelPerformance } from '../services/models'
import type { ModelInfo, ModelMetrics, ModelPerformanceResponse } from '../services/types'

const router = useRouter()
const auth = useAuthStore()

const performance = ref<ModelPerformanceResponse | null>(null)
const loading = ref(true)
const error = ref<string | null>(null)

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 0,
})

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const primaryModel = computed<ModelInfo | null>(() => {
  const record = performance.value

  if (!record) return null

  return (
    record.models.find((model) => model.key === record.primary_model) ??
    record.models[0] ??
    null
  )
})

const metricsAvailable = computed(() =>
  Boolean(primaryModel.value?.metrics?.accuracy !== null && primaryModel.value?.metrics?.accuracy !== undefined),
)

const stats = computed(() => {
  const record = performance.value
  const primary = primaryModel.value
  const metrics = primary?.metrics
  const live = record?.live

  return [
    {
      label: 'Model accuracy',
      value: metrics?.accuracy !== null && metrics?.accuracy !== undefined
        ? formatPercent(metrics.accuracy)
        : 'Not recorded',
      note: 'Held-out test split',
      tone: 'neutral',
      icon: Target,
    },
    {
      label: 'Precision / recall',
      value: metrics
        ? `${formatPercent(metrics.precision)} / ${formatPercent(metrics.recall)}`
        : '—',
      note: 'Fraud class, test split',
      tone: 'warning',
      icon: Gauge,
    },
    {
      label: 'Audit accuracy',
      value: live?.audit_accuracy !== null && live?.audit_accuracy !== undefined
        ? formatPercent(live.audit_accuracy)
        : 'No verdicts yet',
      note: `${live?.resolved_reviews ?? 0} resolved audit reviews`,
      tone: 'success',
      icon: ClipboardCheck,
    },
    {
      label: 'Invoices scored',
      value: numberFormatter.format(live?.total_scored_invoices ?? 0),
      note: `${numberFormatter.format(live?.high_risk_invoices ?? 0)} high risk`,
      tone: 'danger',
      icon: ShieldAlert,
    },
  ]
})

const confusion = computed(() => {
  const matrix = primaryModel.value?.metrics?.confusion_matrix

  if (!matrix || matrix.length < 2 || matrix[0].length < 2) return null

  return {
    trueNegative: matrix[0][0],
    falsePositive: matrix[0][1],
    falseNegative: matrix[1][0],
    truePositive: matrix[1][1],
  }
})

const modelCards = computed(() => {
  const record = performance.value

  if (!record) return []

  return record.models.map((model) => ({
    ...model,
    isPrimary: model.key === record.primary_model,
    accuracyPercent:
      model.metrics?.accuracy !== null && model.metrics?.accuracy !== undefined
        ? Math.round(model.metrics.accuracy * 1000) / 10
        : null,
  }))
})

const warningMessage = computed(() => {
  const record = performance.value

  if (!record) return null

  const missing = record.models.filter(
    (model) => model.status === 'missing' || model.status === 'unreadable',
  )

  if (missing.length) {
    return `${missing.map((model) => model.name).join(', ')} could not be loaded. Run the training script to generate the artifacts.`
  }

  const unmeasured = record.models.filter(
    (model) => model.status === 'metrics_unavailable',
  )

  if (unmeasured.length) {
    return `${unmeasured.map((model) => model.name).join(', ')} were trained before evaluation metrics were recorded. Retrain to capture real held-out accuracy.`
  }

  return null
})

async function loadPerformance(): Promise<void> {
  loading.value = true
  error.value = null

  try {
    performance.value = await fetchModelPerformance()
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

function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'

  return `${(value * 100).toFixed(1)}%`
}

function formatDate(value: string | null): string {
  if (!value) return 'Unknown'

  const parsed = new Date(value)

  return Number.isNaN(parsed.getTime()) ? 'Unknown' : dateFormatter.format(parsed)
}

function formatNumber(value: number | null): string {
  return value === null ? '—' : numberFormatter.format(value)
}

function metricValue(metrics: ModelMetrics | null, key: keyof ModelMetrics): number | null {
  if (!metrics) return null

  const value = metrics[key]

  return typeof value === 'number' ? value : null
}

onMounted(loadPerformance)
</script>

<template>
  <div class="model-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">INVOICE INTELLIGENCE / MODELS</span>
        <h1>Model performance</h1>
        <p>
          Real evaluation scores measured on a held-out test split, plus
          accuracy observed on your own audited invoices.
        </p>
      </div>
      <div class="head-actions">
        <button
          class="ghost-button"
          type="button"
          :disabled="loading"
          @click="loadPerformance"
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
          Audit invoices
        </button>
      </div>
    </header>

    <div v-if="loading" class="state-card">
      <Loader2 :size="20" class="spin" />
      <span>Loading model metrics…</span>
    </div>

    <div v-else-if="error" class="state-card error">
      <AlertTriangle :size="20" />
      <span>{{ error }}</span>
      <button type="button" @click="loadPerformance">
        <RefreshCw :size="16" />
        Retry
      </button>
    </div>

    <template v-else-if="performance">
      <div v-if="warningMessage" class="alert warning">
        <AlertTriangle :size="18" />
        <span>{{ warningMessage }}</span>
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

      <section v-if="primaryModel" class="card score-card">
        <div class="score-main">
          <span class="score-eyebrow">PRODUCTION MODEL · {{ primaryModel.name }}</span>
          <div class="score-value">
            <strong>{{ metricsAvailable ? formatPercent(primaryModel.metrics?.accuracy) : '—' }}</strong>
            <span v-if="metricsAvailable">accuracy</span>
          </div>
          <p>
            Measured on {{ formatNumber(primaryModel.metrics?.test_rows ?? null) }}
            invoices that the model never saw during training
            ({{ formatPercent(primaryModel.metrics?.test_fraud_rows && primaryModel.metrics?.test_rows ? primaryModel.metrics.test_fraud_rows / primaryModel.metrics.test_rows : null) }}
            fraud rate).
          </p>
          <div class="score-meta">
            <span>Trained {{ formatDate(primaryModel.trained_at) }}</span>
            <span>Dataset rows {{ formatNumber(primaryModel.rows) }}</span>
          </div>
        </div>

        <div class="score-metrics">
          <div>
            <span>Precision</span>
            <strong>{{ formatPercent(primaryModel.metrics?.precision) }}</strong>
            <small>Of flagged invoices, how many were fraud</small>
          </div>
          <div>
            <span>Recall</span>
            <strong>{{ formatPercent(primaryModel.metrics?.recall) }}</strong>
            <small>Of fraud invoices, how many were caught</small>
          </div>
          <div>
            <span>F1 score</span>
            <strong>{{ formatPercent(primaryModel.metrics?.f1_score) }}</strong>
            <small>Balance of precision and recall</small>
          </div>
          <div>
            <span>ROC-AUC</span>
            <strong>{{ formatPercent(primaryModel.metrics?.roc_auc) }}</strong>
            <small>Ranking quality across thresholds</small>
          </div>
        </div>
      </section>

      <div class="models-grid">
        <section
          v-for="model in modelCards"
          :key="model.key"
          class="card model-card"
          :class="{ primary: model.isPrimary }"
        >
          <div class="model-head">
            <div class="model-icon">
              <BrainCircuit :size="20" />
            </div>
            <div>
              <div class="model-title">
                <h2>{{ model.name }}</h2>
                <span v-if="model.isPrimary" class="primary-tag">In use</span>
              </div>
              <p>{{ model.algorithm }}</p>
            </div>
          </div>

          <p class="model-description">{{ model.description }}</p>

          <div class="accuracy-row">
            <div>
              <span class="model-metric-label">Held-out accuracy</span>
              <strong class="model-accuracy">
                {{ model.accuracyPercent !== null ? `${model.accuracyPercent}%` : 'Not recorded' }}
              </strong>
            </div>
            <div class="accuracy-meter">
              <span
                :style="{ width: `${model.accuracyPercent ?? 0}%` }"
              ></span>
            </div>
          </div>

          <div class="model-metrics">
            <div>
              <span>Precision</span>
              <strong>{{ formatPercent(metricValue(model.metrics, 'precision')) }}</strong>
            </div>
            <div>
              <span>Recall</span>
              <strong>{{ formatPercent(metricValue(model.metrics, 'recall')) }}</strong>
            </div>
            <div>
              <span>F1</span>
              <strong>{{ formatPercent(metricValue(model.metrics, 'f1_score')) }}</strong>
            </div>
            <div>
              <span>ROC-AUC</span>
              <strong>{{ formatPercent(metricValue(model.metrics, 'roc_auc')) }}</strong>
            </div>
            <div>
              <span>PR-AUC</span>
              <strong>{{ formatPercent(metricValue(model.metrics, 'pr_auc')) }}</strong>
            </div>
            <div>
              <span>Test rows</span>
              <strong>{{ formatNumber(model.metrics?.test_rows ?? null) }}</strong>
            </div>
          </div>

          <div class="model-foot">
            <span>Features: {{ model.features.length }}</span>
            <span>Fraud rows: {{ formatNumber(model.fraud_rows) }}</span>
          </div>
        </section>
      </div>

      <div class="analytics-grid">
        <section class="card panel">
          <div class="panel-heading">
            <div>
              <h2>Live accuracy on your invoices</h2>
              <p>
                Human audit decisions are ground truth for uploaded invoices.
                “Flagged for follow-up” decisions are excluded.
              </p>
            </div>
            <span class="panel-badge">CURRENT WORKSPACE</span>
          </div>

          <div class="live-grid">
            <div class="live-stat">
              <span>Resolved reviews</span>
              <strong>{{ numberFormatter.format(performance.live.resolved_reviews) }}</strong>
              <small>approved + rejected</small>
            </div>
            <div class="live-stat">
              <span>Model agreed</span>
              <strong>{{ numberFormatter.format(performance.live.audit_correct) }}</strong>
              <small>prediction matched verdict</small>
            </div>
            <div class="live-stat accent">
              <span>Audit accuracy</span>
              <strong>
                {{ performance.live.audit_accuracy !== null ? formatPercent(performance.live.audit_accuracy) : '—' }}
              </strong>
              <small>
                {{ performance.live.resolved_reviews === 0 ? 'No decisions yet' : 'Observed, not estimated' }}
              </small>
            </div>
          </div>

          <div class="live-note">
            <Users :size="17" />
            <p>
              {{ performance.live.unreviewed_high_risk }} high-risk invoice{{
                performance.live.unreviewed_high_risk === 1 ? '' : 's'
              }}
              still need an audit decision before live accuracy can grow.
            </p>
          </div>

          <div v-if="performance.live.labeled_invoices" class="labelled-note">
            <CheckCircle2 :size="16" />
            <span>
              Labelled dataset rows: {{ performance.live.labeled_correct }} /
              {{ performance.live.labeled_invoices }} correct
              ({{ formatPercent(performance.live.labeled_accuracy) }}).
            </span>
          </div>
        </section>

        <section class="card panel">
          <div class="panel-heading">
            <div>
              <h2>Confusion matrix</h2>
              <p>{{ primaryModel?.name }} on the held-out test split.</p>
            </div>
            <span class="panel-badge">TEST SPLIT</span>
          </div>

          <div v-if="confusion" class="confusion">
            <div class="confusion-corner">
              <span>Actual</span>
              <small>Predicted</small>
            </div>
            <div class="confusion-head">
              <span>Normal</span>
              <span>Fraud</span>
            </div>
            <div class="confusion-row-label">Normal</div>
            <div class="confusion-cell good">
              <strong>{{ numberFormatter.format(confusion.trueNegative) }}</strong>
              <small>True negative</small>
            </div>
            <div class="confusion-cell bad">
              <strong>{{ numberFormatter.format(confusion.falsePositive) }}</strong>
              <small>False positive</small>
            </div>
            <div class="confusion-row-label">Fraud</div>
            <div class="confusion-cell bad">
              <strong>{{ numberFormatter.format(confusion.falseNegative) }}</strong>
              <small>False negative</small>
            </div>
            <div class="confusion-cell good">
              <strong>{{ numberFormatter.format(confusion.truePositive) }}</strong>
              <small>True positive</small>
            </div>
          </div>

          <p v-else class="empty-text">
            This model has no recorded confusion matrix.
          </p>
        </section>
      </div>

      <section class="card panel">
        <div class="panel-heading">
          <div>
            <h2>Model usage</h2>
            <p>Which model scored the invoices in this workspace.</p>
          </div>
          <Activity :size="19" class="usage-icon" />
        </div>

        <div class="usage-list">
          <div
            v-for="usage in performance.live.model_usage"
            :key="usage.key"
            class="usage-row"
          >
            <span class="usage-name">{{ usage.name }}</span>
            <div class="usage-track">
              <span
                :style="{
                  width: `${
                    performance.live.total_scored_invoices
                      ? (usage.count / performance.live.total_scored_invoices) * 100
                      : 0
                  }%`,
                }"
              ></span>
            </div>
            <strong>{{ numberFormatter.format(usage.count) }}</strong>
          </div>
        </div>

        <p class="method-note">
          Accuracy is the share of test invoices classified correctly. It is
          read directly from the trained model artifact, not estimated here.
          Retrain with
          <code>python -m app.scripts.train_model --data-path app/ml/data/kaggle/training_data.csv</code>
          to refresh the scores.
        </p>
      </section>
    </template>
  </div>
</template>

<style scoped>
.model-view { display: flex; flex-direction: column; gap: 20px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 24px; }
.eyebrow { color: var(--accent-strong); font-size: 11px; font-weight: 750; letter-spacing: 1.8px; }
.page-head h1 { margin: 7px 0 8px; font-size: 34px; letter-spacing: -1.4px; }
.page-head p { max-width: 680px; margin: 0; color: var(--text-muted); font-size: 14px; line-height: 1.65; }
.head-actions { display: flex; align-items: center; gap: 10px; }
.card { border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.panel { padding: 20px; }
.primary-button, .ghost-button { display: inline-flex; align-items: center; justify-content: center; gap: 8px; padding: 11px 16px; border-radius: 8px; font-size: 13px; font-weight: 650; transition: 0.2s ease; }
.primary-button { border: 0; background: var(--accent); color: white; }
.primary-button:hover { background: var(--accent-hover); transform: translateY(-1px); }
.ghost-button { border: 1px solid var(--border-strong); background: transparent; color: var(--text-muted); }
.ghost-button:hover:not(:disabled) { background: var(--surface-hover); }
.ghost-button:disabled { opacity: 0.6; cursor: not-allowed; }
.alert { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-radius: 9px; font-size: 13px; line-height: 1.5; }
.alert.warning { border: 1px solid var(--warning-border); background: var(--warning-soft); color: var(--warning-deep); }
.stats-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; }
.stat-card { display: flex; align-items: flex-start; gap: 12px; padding: 17px; }
.stat-icon { display: grid; place-items: center; flex: 0 0 38px; height: 38px; border-radius: 10px; }
.stat-icon.neutral { background: var(--accent-soft); color: var(--accent-strong); }
.stat-icon.success { background: var(--success-soft); color: var(--success); }
.stat-icon.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.stat-icon.danger { background: var(--danger-soft); color: var(--danger-strong); }
.stat-card > div { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.stat-label { color: var(--text-muted); font-size: 12.5px; }
.stat-value { font-size: 23px; letter-spacing: -0.7px; line-height: 1.2; }
.stat-card small { color: var(--text-faint); font-size: 11.5px; }
.score-card { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); overflow: hidden; }
.score-main { padding: 28px; background: var(--contrast-surface); color: var(--contrast-text); }
.score-eyebrow { color: var(--accent-soft-text); font-size: 10px; font-weight: 750; letter-spacing: 1.6px; }
.score-value { display: flex; align-items: baseline; gap: 10px; margin: 14px 0 10px; }
.score-value strong { font-size: 58px; line-height: 1; letter-spacing: -3px; color: var(--accent-strong); }
.score-value span { font-size: 13px; color: var(--contrast-muted); }
.score-main p { max-width: 460px; margin: 0; color: var(--contrast-muted); font-size: 12.5px; line-height: 1.65; }
.score-meta { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 20px; padding-top: 14px; border-top: 1px solid var(--contrast-border); color: var(--contrast-subtle); font-size: 11.5px; }
.score-metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; background: var(--border-soft); }
.score-metrics > div { display: flex; flex-direction: column; gap: 4px; padding: 20px; background: var(--surface); }
.score-metrics span { color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.8px; text-transform: uppercase; }
.score-metrics strong { font-size: 24px; letter-spacing: -0.8px; }
.score-metrics small { color: var(--text-faint); font-size: 11px; line-height: 1.4; }
.models-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.model-card { padding: 20px; }
.model-card.primary { border-color: var(--accent-border); box-shadow: 0 10px 30px var(--shadow-soft); }
.model-head { display: flex; align-items: flex-start; gap: 12px; }
.model-icon { display: grid; place-items: center; flex: 0 0 40px; height: 40px; border-radius: 10px; background: var(--accent-soft); color: var(--accent-strong); }
.model-title { display: flex; align-items: center; gap: 8px; }
.model-title h2 { margin: 0; font-size: 17px; letter-spacing: -0.4px; }
.primary-tag { padding: 3px 7px; border-radius: 999px; background: var(--accent-soft); color: var(--accent-strong); font-size: 9.5px; font-weight: 750; text-transform: uppercase; letter-spacing: 0.6px; }
.model-head p { margin: 3px 0 0; color: var(--text-faint); font-size: 11.5px; }
.model-description { min-height: 36px; margin: 14px 0 16px; color: var(--text-muted); font-size: 12.5px; line-height: 1.55; }
.accuracy-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 18px; padding: 14px; border-radius: 10px; background: var(--surface-sunken); }
.model-metric-label { display: block; color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.8px; text-transform: uppercase; }
.model-accuracy { display: block; margin-top: 3px; font-size: 27px; letter-spacing: -1px; }
.accuracy-meter { flex: 0 0 120px; height: 8px; overflow: hidden; border-radius: 999px; background: var(--border); }
.accuracy-meter span { display: block; height: 100%; border-radius: 999px; background: var(--accent); }
.model-metrics { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1px; margin-top: 16px; background: var(--border-soft); border-radius: 10px; overflow: hidden; }
.model-metrics > div { display: flex; flex-direction: column; gap: 3px; padding: 11px; background: var(--surface); }
.model-metrics span { color: var(--text-faint); font-size: 9.5px; font-weight: 750; letter-spacing: 0.7px; text-transform: uppercase; }
.model-metrics strong { font-size: 14px; }
.model-foot { display: flex; justify-content: space-between; gap: 12px; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border-soft); color: var(--text-faint); font-size: 11px; }
.analytics-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; align-items: start; }
.panel-heading { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.panel-heading h2 { margin: 0 0 5px; font-size: 17px; letter-spacing: -0.4px; }
.panel-heading p { margin: 0; color: var(--text-muted); font-size: 12.5px; line-height: 1.55; }
.panel-badge { padding: 5px 9px; border-radius: 999px; background: var(--accent-soft-strong); color: var(--accent-soft-text); font-size: 10px; font-weight: 700; white-space: nowrap; }
.usage-icon { color: var(--accent-strong); }
.live-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.live-stat { display: flex; flex-direction: column; gap: 3px; padding: 14px; border: 1px solid var(--border); border-radius: 10px; background: var(--surface-sunken); }
.live-stat span { color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.7px; text-transform: uppercase; }
.live-stat strong { font-size: 23px; letter-spacing: -0.7px; }
.live-stat small { color: var(--text-faint); font-size: 10.5px; }
.live-stat.accent { border-color: var(--accent-border); background: var(--accent-soft); }
.live-stat.accent strong { color: var(--accent-strong); }
.live-note, .labelled-note { display: flex; align-items: flex-start; gap: 9px; margin-top: 14px; padding: 11px 12px; border-radius: 9px; background: var(--warning-soft); color: var(--warning-deep); }
.live-note p { margin: 0; font-size: 12px; line-height: 1.55; }
.labelled-note { margin-top: 8px; background: var(--success-soft-strong); color: var(--success-soft-text); font-size: 12px; line-height: 1.5; }
.confusion { display: grid; grid-template-columns: 96px 1fr 1fr; gap: 6px; }
.confusion-corner, .confusion-head span, .confusion-row-label { display: flex; align-items: center; justify-content: center; color: var(--text-faint); font-size: 10px; font-weight: 750; letter-spacing: 0.7px; text-transform: uppercase; }
.confusion-corner { flex-direction: column; gap: 2px; }
.confusion-corner small { font-size: 9px; font-weight: 600; letter-spacing: 0; text-transform: none; }
.confusion-head span { padding: 4px 0; }
.confusion-row-label { justify-content: flex-start; padding-left: 6px; }
.confusion-cell { display: flex; flex-direction: column; gap: 2px; padding: 13px; border-radius: 9px; }
.confusion-cell strong { font-size: 20px; letter-spacing: -0.5px; }
.confusion-cell small { font-size: 10.5px; }
.confusion-cell.good { background: var(--success-soft-strong); color: var(--success-soft-text); }
.confusion-cell.bad { background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.usage-list { display: flex; flex-direction: column; gap: 12px; }
.usage-row { display: flex; align-items: center; gap: 12px; font-size: 12.5px; }
.usage-name { flex: 0 0 160px; color: var(--text-muted); }
.usage-track { flex: 1; height: 8px; overflow: hidden; border-radius: 999px; background: var(--surface-tint); }
.usage-track span { display: block; height: 100%; border-radius: 999px; background: var(--accent); }
.usage-row strong { width: 40px; text-align: right; }
.method-note { display: flex; flex-direction: column; gap: 6px; margin: 18px 0 0; padding-top: 14px; border-top: 1px solid var(--border-soft); color: var(--text-subtle); font-size: 11.5px; line-height: 1.55; }
.method-note code { padding: 2px 5px; border-radius: 4px; background: var(--surface-tint); color: var(--text-muted); font-size: 10.5px; }
.text-button { display: inline-flex; align-items: center; gap: 4px; align-self: flex-start; padding: 0; border: 0; background: transparent; color: var(--accent-strong); font-size: 11.5px; font-weight: 650; }
.text-button:hover { color: var(--accent-deep); }
.empty-text { margin: 0; color: var(--text-faint); font-size: 12.5px; }
.state-card { display: flex; align-items: center; gap: 12px; padding: 22px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); color: var(--text-muted); font-size: 13px; }
.state-card.error { border-color: var(--danger-border); background: var(--danger-soft-strong); color: var(--danger-soft-text); }
.state-card button { display: inline-flex; align-items: center; gap: 5px; margin-left: auto; padding: 6px 10px; border: 1px solid var(--danger-border); border-radius: 7px; background: transparent; color: inherit; font-size: 12px; }
.spin { animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (max-width: 1100px) {
  .score-card { grid-template-columns: 1fr; }
  .models-grid, .analytics-grid { grid-template-columns: 1fr; }
  .stats-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 700px) {
  .page-head { flex-direction: column; }
  .page-head h1 { font-size: 29px; }
  .head-actions { width: 100%; }
  .head-actions > * { flex: 1; }
  .stats-grid { grid-template-columns: 1fr 1fr; }
  .score-main { padding: 22px; }
  .score-value strong { font-size: 46px; }
  .score-metrics { grid-template-columns: 1fr; }
  .model-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .live-grid { grid-template-columns: 1fr; }
  .confusion { grid-template-columns: 72px 1fr 1fr; }
  .usage-name { flex-basis: 100px; }
}
</style>
