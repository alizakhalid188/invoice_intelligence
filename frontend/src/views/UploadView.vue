<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertTriangle,
  BrainCircuit,
  Building2,
  CheckCircle2,
  Download,
  FileCheck2,
  FileJson,
  FileSpreadsheet,
  FileText,
  FileUp,
  LayoutDashboard,
  Loader2,
  RotateCcw,
  ShieldAlert,
  Sparkles,
  UploadCloud,
  X,
} from 'lucide-vue-next'

import { uploadInvoiceFile } from '../services/invoices'
import { apiErrorMessage } from '../services/api'
import {
  downloadBlob,
  downloadJson,
  escapeCsvCell,
  timestampedFilename,
} from '../services/report'
import type { UploadIssue, UploadResult } from '../services/types'

const MAX_SIZE = 25 * 1024 * 1024
const ACCEPTED_EXTENSIONS = ['.csv', '.xlsx', '.pdf']

const router = useRouter()

const fileInput = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const isDragging = ref(false)
const status = ref<'idle' | 'uploading' | 'done'>('idle')
const progress = ref(0)
const error = ref<string | null>(null)
const result = ref<UploadResult | null>(null)

const isUploading = computed(() => status.value === 'uploading')
const canSubmit = computed(() => Boolean(selectedFile.value) && !isUploading.value)

const fileSizeLabel = computed(() => {
  if (!selectedFile.value) return ''

  const kilobytes = selectedFile.value.size / 1024

  if (kilobytes < 1024) return `${kilobytes.toFixed(0)} KB`

  return `${(kilobytes / 1024).toFixed(1)} MB`
})

const selectedFileIcon = computed(() =>
  selectedFile.value?.name.toLowerCase().endsWith('.pdf')
    ? FileText
    : FileSpreadsheet,
)

const riskSegments = computed(() => {
  const record = result.value
  const total = record
    ? record.low_risk_count + record.medium_risk_count + record.high_risk_count
    : 0

  const levels = [
    { level: 'Low', tone: 'low', count: record?.low_risk_count ?? 0 },
    { level: 'Medium', tone: 'medium', count: record?.medium_risk_count ?? 0 },
    { level: 'High', tone: 'high', count: record?.high_risk_count ?? 0 },
  ]

  return levels.map((item) => ({
    ...item,
    percent: total > 0 ? Math.round((item.count / total) * 100) : 0,
  }))
})

const summaryCards = computed(() => {
  const record = result.value

  if (!record) return []

  return [
    {
      label: 'Rows processed',
      value: record.total_records,
      note: 'Found in the uploaded file',
      tone: 'neutral',
      icon: FileSpreadsheet,
    },
    {
      label: 'Imported & scored',
      value: record.imported,
      note: 'Saved to your workspace',
      tone: 'success',
      icon: FileCheck2,
    },
    {
      label: 'High risk',
      value: record.high_risk_count,
      note: 'Requires review',
      tone: 'danger',
      icon: ShieldAlert,
    },
    {
      label: 'Medium risk',
      value: record.medium_risk_count,
      note: 'Monitor closely',
      tone: 'warning',
      icon: AlertTriangle,
    },
    {
      label: 'Unregistered vendors',
      value: record.unregistered_vendor_count,
      note: 'Missing from the vendor registry',
      tone: 'warning',
      icon: Building2,
    },
    {
      label: 'Skipped rows',
      value: record.duplicates_count + record.invalid_count,
      note: 'Duplicates or invalid data',
      tone: 'muted',
      icon: X,
    },
  ]
})

const hasIssues = computed(() => {
  const record = result.value
  return Boolean(
    record &&
      (record.duplicates.length > 0 || record.invalid_records.length > 0),
  )
})

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
})

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

function formatAmount(value: number): string {
  return numberFormatter.format(value)
}

function formatDate(value: string | null): string {
  if (!value) return '—'

  const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value)

  return Number.isNaN(parsed.getTime()) ? '—' : dateFormatter.format(parsed)
}

function riskClass(level: string): string {
  const normalized = (level ?? '').toLowerCase()

  return normalized === 'high' || normalized === 'medium' ? normalized : 'low'
}

function modelLabel(model: string): string {
  return model === 'naive_bayes'
    ? 'Gaussian Naive Bayes'
    : 'Logistic Regression'
}

function validateFile(file: File): string | null {
  const name = file.name.toLowerCase()
  const supported = ACCEPTED_EXTENSIONS.some((extension) =>
    name.endsWith(extension),
  )

  if (!supported) return 'Only CSV, XLSX and PDF files are supported.'

  if (file.size === 0) return 'The selected file is empty.'

  if (file.size > MAX_SIZE) return 'The file is larger than 25 MB.'

  return null
}

function handleFiles(files: FileList | null): void {
  const file = files?.[0]

  if (!file) return

  const validationError = validateFile(file)

  if (validationError) {
    error.value = validationError
    selectedFile.value = null
    return
  }

  selectedFile.value = file
  error.value = null
  result.value = null
  status.value = 'idle'
  progress.value = 0
}

function chooseFile(): void {
  fileInput.value?.click()
}

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  handleFiles(input.files)
  input.value = ''
}

function onDrop(event: DragEvent): void {
  event.preventDefault()
  isDragging.value = false
  handleFiles(event.dataTransfer?.files ?? null)
}

function onDragOver(event: DragEvent): void {
  event.preventDefault()
  isDragging.value = true
}

function onDragLeave(): void {
  isDragging.value = false
}

function clearFile(): void {
  selectedFile.value = null
  status.value = 'idle'
  progress.value = 0
  error.value = null
  result.value = null
}

async function submit(): Promise<void> {
  if (!selectedFile.value || isUploading.value) return

  status.value = 'uploading'
  progress.value = 0
  error.value = null
  result.value = null

  try {
    const record = await uploadInvoiceFile(selectedFile.value, (percent) => {
      progress.value = Math.max(progress.value, percent)
    })

    progress.value = 100
    result.value = record
    status.value = 'done'
  } catch (err) {
    error.value = apiErrorMessage(err)
    status.value = 'idle'
    progress.value = 0
  }
}

function resetAll(): void {
  clearFile()
}

function downloadSample(): void {
  const sample = [
    'vendor_name,invoice_number,invoice_date,due_date,amount,tax_amount,vendor_email,tax_number',
    'ABC Suppliers,INV-1001,2026-11-01,2026-12-01,25000,4500,abc@example.com,TAX-101',
    'XYZ Traders,INV-1002,2026-11-05,2026-12-05,18000,3240,xyz@example.com,TAX-102',
  ].join('\r\n')

  downloadBlob('invoice-upload-template.csv', sample, 'text/csv')
}

function downloadReport(): void {
  const record = result.value

  if (!record) return

  const lines: string[][] = [
    ['Invoice Intelligence — Risk Analysis Report'],
    ['Generated', new Date().toLocaleString()],
    ['Source file', selectedFile.value?.name ?? '—'],
    ['Scoring model', 'Logistic Regression'],
    [],
    ['Summary'],
    ['Total records', String(record.total_records)],
    ['Imported and scored', String(record.imported)],
    ['High risk', String(record.high_risk_count)],
    ['Medium risk', String(record.medium_risk_count)],
    ['Low risk', String(record.low_risk_count)],
    ['Unregistered vendors', String(record.unregistered_vendor_count)],
    ['Duplicates skipped', String(record.duplicates_count)],
    ['Invalid rows', String(record.invalid_count)],
    [],
    ['Scored invoices'],
    [
      'Invoice number',
      'Vendor',
      'Vendor registered',
      'Invoice date',
      'Due date',
      'Amount',
      'Tax amount',
      'Risk score (%)',
      'Risk level',
      'Prediction',
      'Risk indicators',
      'Model',
    ],
    ...record.predictions.map((prediction) => [
      prediction.invoice_number,
      prediction.vendor_name,
      prediction.vendor_registered ? 'Yes' : 'No',
      prediction.invoice_date,
      prediction.due_date ?? '',
      String(prediction.amount),
      String(prediction.tax_amount),
      String(prediction.risk_probability),
      prediction.risk_level,
      prediction.prediction,
      prediction.risk_indicators.join('; '),
      modelLabel(prediction.model_used),
    ]),
  ]

  const csv = lines
    .map((line) => line.map(escapeCsvCell).join(','))
    .join('\r\n')

  downloadBlob(
    timestampedFilename('invoice-risk-report', 'csv'),
    csv,
    'text/csv',
  )
}

function downloadReportJson(): void {
  const record = result.value

  if (!record) return

  downloadJson(timestampedFilename('invoice-risk-report', 'json'), {
    generated_at: new Date().toISOString(),
    source_file: selectedFile.value?.name ?? null,
    model: 'logistic_regression',
    summary: {
      total_records: record.total_records,
      imported: record.imported,
      high_risk: record.high_risk_count,
      medium_risk: record.medium_risk_count,
      low_risk: record.low_risk_count,
      registered_vendors: record.registered_vendor_count,
      unregistered_vendors: record.unregistered_vendor_count,
      duplicates: record.duplicates_count,
      invalid: record.invalid_count,
    },
    predictions: record.predictions,
    duplicates: record.duplicates,
    invalid_records: record.invalid_records,
  })
}

function issueLabel(issue: UploadIssue): string {
  return issue.invoice_number
    ? `${issue.invoice_number} — ${issue.reason}`
    : issue.reason
}
</script>

<template>
  <div class="upload-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">MODEL-ASSISTED INTAKE</span>
        <h1>Upload invoices</h1>
        <p>
          Import a CSV, Excel or PDF file and every invoice is scored by the
          trained fraud-detection model.
        </p>
      </div>
      <button class="ghost-button" type="button" @click="downloadSample">
        <Download :size="17" /> Sample template
      </button>
    </header>

    <div v-if="!result" class="upload-grid">
      <section class="card upload-card">
        <div
          class="dropzone"
          :class="{ dragging: isDragging, filled: selectedFile }"
          role="button"
          tabindex="0"
          @click="chooseFile"
          @keydown.enter="chooseFile"
          @keydown.space.prevent="chooseFile"
          @dragover="onDragOver"
          @dragleave="onDragLeave"
          @drop="onDrop"
        >
          <input
            ref="fileInput"
            class="file-input"
            type="file"
            accept=".csv,.xlsx,.pdf"
            @click.stop
            @change="onFileChange"
          />

          <span class="dropzone-icon">
            <FileUp :size="28" />
          </span>

          <h2>Drop your invoice file here</h2>
          <p>
            or <span class="browse-link">browse files</span> from your computer
          </p>

          <div class="format-chips">
            <span>CSV</span>
            <span>XLSX</span>
            <span>PDF</span>
            <span>Up to 25 MB</span>
          </div>
        </div>

        <div v-if="selectedFile" class="file-row">
          <span class="file-icon">
            <component :is="selectedFileIcon" :size="20" />
          </span>
          <div class="file-meta">
            <strong>{{ selectedFile.name }}</strong>
            <small>{{ fileSizeLabel }} · ready to analyze</small>
          </div>
          <button
            class="icon-button"
            type="button"
            aria-label="Remove selected file"
            :disabled="isUploading"
            @click.stop="clearFile"
          >
            <X :size="18" />
          </button>
        </div>

        <div v-if="error" class="alert error" role="alert">
          <AlertTriangle :size="18" />
          <span>{{ error }}</span>
        </div>

        <div class="upload-actions">
          <div v-if="isUploading" class="progress-block">
            <div class="progress-track">
              <div
                class="progress-fill"
                :style="{ width: Math.max(progress, 4) + '%' }"
              ></div>
            </div>
            <small>
              {{
                progress < 100
                  ? `Uploading file… ${progress}%`
                  : 'Running the trained model on every invoice…'
              }}
            </small>
          </div>

          <button
            class="primary-button"
            type="button"
            :disabled="!canSubmit"
            @click="submit"
          >
            <Loader2 v-if="isUploading" :size="18" class="spin" />
            <Sparkles v-else :size="18" />
            {{ isUploading ? 'Analyzing invoices…' : 'Upload & analyze' }}
          </button>
        </div>
      </section>

      <aside class="side-stack">
        <section class="card how-card">
          <h2>What happens next</h2>
          <ol class="steps">
            <li>
              <span class="step-number">1</span>
              <div>
                <strong>Validation</strong>
                <p>Rows and PDF fields are checked for required values, valid dates and duplicate invoices.</p>
              </div>
            </li>
            <li>
              <span class="step-number">2</span>
              <div>
                <strong>Model scoring</strong>
                <p>The logistic regression model assigns a risk score and level to each invoice.</p>
              </div>
            </li>
            <li>
              <span class="step-number">3</span>
              <div>
                <strong>Report</strong>
                <p>A complete risk report is generated, ready to download as CSV or JSON.</p>
              </div>
            </li>
          </ol>
        </section>

        <section class="card model-card">
          <span class="model-icon"><BrainCircuit :size="22" /></span>
          <div>
            <strong>Logistic Regression</strong>
            <p>Trained fraud-risk classifier</p>
          </div>
          <span class="model-status">
            <CheckCircle2 :size="14" /> Active
          </span>
        </section>

        <section class="card required-card">
          <h2>Required fields</h2>
          <div class="required-list">
            <code>vendor_name</code>
            <code>invoice_number</code>
            <code>invoice_date</code>
            <code>amount</code>
          </div>
          <p>
            Optional: <code>due_date</code>, <code>tax_amount</code>,
            <code>vendor_email</code> and <code>tax_number</code>.
          </p>
          <p>
            For PDFs these fields are read automatically from the invoice text.
            Upload one invoice per PDF; scanned image-only PDFs need OCR first.
          </p>
        </section>
      </aside>
    </div>

    <section v-else class="report">
      <div class="card report-head">
        <div class="report-title">
          <span class="report-check"><CheckCircle2 :size="22" /></span>
          <div>
            <span class="eyebrow">ANALYSIS COMPLETE</span>
            <h2>Invoice risk report</h2>
            <p>
              {{ result.imported }} of {{ result.total_records }} rows were
              imported and scored by the trained model.
            </p>
          </div>
        </div>

        <div class="report-actions">
          <button
            class="ghost-button"
            type="button"
            @click="router.push('/dashboard')"
          >
            <LayoutDashboard :size="16" /> Dashboard
          </button>
          <button class="ghost-button" type="button" @click="resetAll">
            <RotateCcw :size="16" /> Upload another
          </button>
          <button class="ghost-button" type="button" @click="downloadReportJson">
            <FileJson :size="16" /> JSON
          </button>
          <button class="primary-button" type="button" @click="downloadReport">
            <Download :size="17" /> Download report
          </button>
        </div>
      </div>

      <div class="summary-grid">
        <article
          v-for="card in summaryCards"
          :key="card.label"
          class="card summary-card"
        >
          <span class="summary-icon" :class="card.tone">
            <component :is="card.icon" :size="19" />
          </span>
          <div>
            <span class="summary-label">{{ card.label }}</span>
            <strong class="summary-value">{{ card.value }}</strong>
            <small>{{ card.note }}</small>
          </div>
        </article>
      </div>

      <section class="card risk-card">
        <div class="section-heading">
          <div>
            <h2>Risk distribution</h2>
            <p>Scored invoices grouped by model risk level.</p>
          </div>
          <span class="section-badge">{{ result.imported }} scored</span>
        </div>

        <div class="distribution-bar">
          <span
            v-for="segment in riskSegments"
            :key="segment.level"
            :class="segment.tone + '-bar'"
            :style="{ flex: Math.max(segment.count, 0) }"
            :title="`${segment.level}: ${segment.count}`"
          ></span>
        </div>

        <div class="distribution-legend">
          <div v-for="segment in riskSegments" :key="segment.level">
            <i class="dot" :class="segment.tone + '-dot'"></i>
            <span>{{ segment.level }} risk</span>
            <strong>{{ segment.count }}</strong>
            <small>{{ segment.percent }}%</small>
          </div>
        </div>
      </section>

      <section class="card table-card">
        <div class="section-heading">
          <div>
            <h2>Model results</h2>
            <p>Every invoice that was saved and scored from this upload.</p>
          </div>
          <span class="section-badge">
            {{ result.predictions.length }} predictions
          </span>
        </div>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Invoice</th>
                <th>Vendor</th>
                <th>Vendor check</th>
                <th>Date</th>
                <th>Amount</th>
                <th>Risk score</th>
                <th>Level</th>
                <th>Prediction</th>
                <th>Indicators</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="result.predictions.length === 0">
                <td colspan="9" class="empty-row">
                  No invoices were scored. Check the skipped rows below.
                </td>
              </tr>
              <tr
                v-for="prediction in result.predictions"
                :key="prediction.invoice_number"
              >
                <td class="invoice-cell">{{ prediction.invoice_number }}</td>
                <td class="strong-cell">{{ prediction.vendor_name }}</td>
                <td>
                  <span
                    class="vendor-check"
                    :class="prediction.vendor_registered ? 'registered' : 'unknown'"
                  >
                    <CheckCircle2 v-if="prediction.vendor_registered" :size="13" />
                    <ShieldAlert v-else :size="13" />
                    {{ prediction.vendor_registered ? 'Registered' : 'Unknown' }}
                  </span>
                </td>
                <td>{{ formatDate(prediction.invoice_date) }}</td>
                <td class="strong-cell">{{ formatAmount(prediction.amount) }}</td>
                <td>
                  <div class="score-cell">
                    <span class="score-bar">
                      <i
                        :class="riskClass(prediction.risk_level)"
                        :style="{ width: Math.min(prediction.risk_probability, 100) + '%' }"
                      ></i>
                    </span>
                    <span>{{ prediction.risk_probability }}%</span>
                  </div>
                </td>
                <td>
                  <span class="risk-badge" :class="riskClass(prediction.risk_level)">
                    {{ prediction.risk_level }}
                  </span>
                </td>
                <td>
                  <span
                    class="prediction-badge"
                    :class="prediction.prediction === 'Suspicious' ? 'suspicious' : 'normal'"
                  >
                    {{ prediction.prediction }}
                  </span>
                </td>
                <td>
                  <div v-if="prediction.risk_indicators.length" class="indicator-list">
                    <span
                      v-for="indicator in prediction.risk_indicators"
                      :key="indicator"
                      class="indicator-chip"
                    >
                      {{ indicator }}
                    </span>
                  </div>
                  <span v-else class="muted-cell">None</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-if="hasIssues" class="card issues-card">
        <div class="section-heading">
          <div>
            <h2>Skipped rows</h2>
            <p>These rows were not imported, with the reason for each one.</p>
          </div>
          <span class="section-badge">
            {{ result.duplicates_count + result.invalid_count }} skipped
          </span>
        </div>

        <div class="issue-grid">
          <div v-if="result.duplicates.length" class="issue-group">
            <h3><FileSpreadsheet :size="16" /> Duplicates ({{ result.duplicates.length }})</h3>
            <ul>
              <li v-for="issue in result.duplicates" :key="`dup-${issue.row}`">
                <span class="issue-row">Row {{ issue.row }}</span>
                <span>{{ issueLabel(issue) }}</span>
              </li>
            </ul>
          </div>

          <div v-if="result.invalid_records.length" class="issue-group">
            <h3><AlertTriangle :size="16" /> Invalid rows ({{ result.invalid_records.length }})</h3>
            <ul>
              <li v-for="issue in result.invalid_records" :key="`invalid-${issue.row}`">
                <span class="issue-row">Row {{ issue.row }}</span>
                <span>{{ issueLabel(issue) }}</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <p class="report-footnote">
        <UploadCloud :size="15" />
        Report generated on {{ new Date().toLocaleString() }} using the
        Logistic Regression model. Download it before leaving this page.
      </p>
    </section>
  </div>
</template>

<style scoped>
.upload-view {
  display: flex;
  flex-direction: column;
  gap: 26px;
}

.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
}

.eyebrow {
  color: #a45c32;
  font-size: 12px;
  font-weight: 750;
  letter-spacing: 1.6px;
}

.page-head h1 {
  margin: 10px 0 8px;
  font-size: 36px;
  letter-spacing: -1.3px;
}

.page-head p {
  max-width: 640px;
  margin: 0;
  color: var(--muted);
  font-size: 15px;
  line-height: 1.6;
}

.upload-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(300px, 0.8fr);
  gap: 20px;
  align-items: start;
}

.card {
  border: 1px solid #e5ddcf;
  border-radius: 16px;
  background: var(--off-white);
}

.upload-card {
  padding: 22px;
}

.dropzone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 320px;
  padding: 38px 26px;
  border: 2px dashed #d9cdb9;
  border-radius: 14px;
  background: #faf6ed;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
}

.dropzone:hover,
.dropzone.dragging {
  border-color: var(--orange);
  background: #fdf2e7;
}

.dropzone:focus-visible {
  outline: 3px solid rgba(233, 120, 54, 0.3);
  outline-offset: 3px;
}

.dropzone.filled {
  min-height: 240px;
  border-color: #7d9a72;
  background: #f4f8ef;
}

.file-input {
  display: none;
}

.dropzone-icon {
  display: grid;
  place-items: center;
  width: 62px;
  height: 62px;
  border-radius: 16px;
  background: #f3e3d6;
  color: #b9622f;
}

.dropzone h2 {
  margin: 4px 0 0;
  font-size: 20px;
  letter-spacing: -0.4px;
}

.dropzone p {
  margin: 0;
  color: var(--muted);
  font-size: 14px;
}

.browse-link {
  color: #b85e2c;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.format-chips {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  flex-wrap: wrap;
  justify-content: center;
}

.format-chips span {
  padding: 6px 12px;
  border: 1px solid #e5ddcf;
  border-radius: 999px;
  background: #fffdf8;
  color: #857f74;
  font-size: 12px;
  font-weight: 650;
}

.file-row {
  display: flex;
  align-items: center;
  gap: 13px;
  margin-top: 18px;
  padding: 14px 16px;
  border: 1px solid #e0e7d8;
  border-radius: 12px;
  background: #f6f9f2;
}

.file-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 10px;
  background: #e5eedd;
  color: #567b59;
}

.file-meta {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.file-meta strong {
  overflow: hidden;
  font-size: 14px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-meta small {
  color: var(--muted);
  font-size: 12.5px;
}

.icon-button {
  display: grid;
  place-items: center;
  padding: 7px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: #8a8479;
}

.icon-button:hover {
  background: #e8e4dc;
  color: #3b3a34;
}

.alert {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
  padding: 13px 15px;
  border-radius: 11px;
  font-size: 13.5px;
  line-height: 1.5;
}

.alert.error {
  border: 1px solid #ebc7c0;
  background: #fbeeeb;
  color: #a5453a;
}

.upload-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 18px;
  margin-top: 20px;
  flex-wrap: wrap;
}

.progress-block {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 7px;
  min-width: 200px;
}

.progress-track {
  height: 8px;
  overflow: hidden;
  border-radius: 999px;
  background: #ece5d9;
}

.progress-fill {
  height: 100%;
  border-radius: 999px;
  background: var(--orange);
  transition: width 0.25s ease;
}

.progress-block small {
  color: var(--muted);
  font-size: 12.5px;
}

.primary-button,
.ghost-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  padding: 12px 18px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 650;
  transition: 0.2s ease;
}

.primary-button {
  border: 1px solid var(--orange);
  background: var(--orange);
  color: #fff;
}

.primary-button:hover:not(:disabled) {
  background: #d96527;
  transform: translateY(-1px);
}

.primary-button:disabled {
  border-color: #dccfc0;
  background: #e3d9cc;
  color: #a39b8f;
  cursor: not-allowed;
}

.ghost-button {
  border: 1px solid #ddd3c3;
  background: #faf7f0;
  color: #4c483f;
}

.ghost-button:hover {
  background: #f0eae0;
}

.side-stack {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.how-card,
.required-card {
  padding: 22px;
}

.how-card h2,
.required-card h2,
.section-heading h2 {
  margin: 0 0 6px;
  font-size: 18px;
  letter-spacing: -0.35px;
}

.steps {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin: 18px 0 0;
  padding: 0;
  list-style: none;
}

.steps li {
  display: flex;
  gap: 13px;
}

.step-number {
  display: grid;
  place-items: center;
  flex: 0 0 30px;
  height: 30px;
  border-radius: 50%;
  background: #f3e3d6;
  color: #b9622f;
  font-size: 13px;
  font-weight: 750;
}

.steps strong {
  font-size: 14px;
}

.steps p {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.55;
}

.model-card {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 18px 20px;
}

.model-icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 11px;
  background: #ece4f4;
  color: #7c5aa6;
}

.model-card div {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
}

.model-card strong {
  font-size: 14px;
}

.model-card p {
  margin: 0;
  color: var(--muted);
  font-size: 12.5px;
}

.model-status {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 10px;
  border-radius: 999px;
  background: #e7eddf;
  color: #567b59;
  font-size: 12px;
  font-weight: 700;
}

.required-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 14px 0 12px;
}

.required-list code,
.required-card p code {
  padding: 5px 9px;
  border-radius: 7px;
  background: #f1ece2;
  color: #6b513a;
  font-size: 12.5px;
}

.required-card p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 2;
}

.report {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.report-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 22px;
  flex-wrap: wrap;
}

.report-title {
  display: flex;
  align-items: center;
  gap: 15px;
}

.report-check {
  display: grid;
  place-items: center;
  flex: 0 0 48px;
  height: 48px;
  border-radius: 13px;
  background: #e7eddf;
  color: #567b59;
}

.report-title h2 {
  margin: 7px 0 5px;
  font-size: 23px;
  letter-spacing: -0.6px;
}

.report-title p {
  margin: 0;
  color: var(--muted);
  font-size: 14px;
}

.report-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 14px;
}

.summary-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 17px;
}

.summary-icon {
  display: grid;
  place-items: center;
  flex: 0 0 38px;
  height: 38px;
  border-radius: 10px;
}

.summary-icon.neutral { background: #f3e3d6; color: #b9622f; }
.summary-icon.success { background: #e7eddf; color: #567b59; }
.summary-icon.danger { background: #f5e1dc; color: #b34b3f; }
.summary-icon.warning { background: #f5ecd7; color: #a47723; }
.summary-icon.muted { background: #ece8e0; color: #7d776c; }

.summary-card > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.summary-label {
  color: var(--muted);
  font-size: 13px;
}

.summary-value {
  font-size: 26px;
  letter-spacing: -0.8px;
  line-height: 1.2;
}

.summary-card small {
  color: #999287;
  font-size: 12px;
}

.risk-card,
.table-card,
.issues-card {
  padding: 22px;
}

.section-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 15px;
}

.section-heading p {
  margin: 0;
  color: var(--muted);
  font-size: 13.5px;
}

.section-badge {
  padding: 6px 11px;
  border: 1px solid #e5ddcf;
  border-radius: 999px;
  color: #857f74;
  font-size: 12px;
  font-weight: 650;
  white-space: nowrap;
}

.distribution-bar {
  display: flex;
  height: 12px;
  gap: 3px;
  margin: 20px 0 18px;
  overflow: hidden;
  border-radius: 999px;
  background: #f0ebe1;
}

.distribution-bar span {
  display: block;
  min-width: 0;
  transition: flex 0.3s ease;
}

.low-bar { background: #78916a; }
.medium-bar { background: #d99a36; }
.high-bar { background: #c94b3c; }

.distribution-legend {
  display: flex;
  gap: 28px;
  flex-wrap: wrap;
}

.distribution-legend div {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.distribution-legend span {
  color: #6e695f;
}

.distribution-legend strong {
  font-size: 13px;
}

.distribution-legend small {
  color: #918b80;
}

.dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
}

.low-dot { background: #78916a; }
.medium-dot { background: #d99a36; }
.high-dot { background: #c94b3c; }

.table-card {
  padding-bottom: 8px;
}

.table-scroll {
  margin-top: 16px;
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  white-space: nowrap;
}

thead {
  background: #f5f0e7;
}

th {
  padding: 12px 14px;
  color: #8d867a;
  font-size: 11.5px;
  font-weight: 750;
  letter-spacing: 0.6px;
  text-transform: uppercase;
}

td {
  padding: 14px;
  border-top: 1px solid #eee8de;
  color: #797368;
  font-size: 13px;
  vertical-align: middle;
}

.invoice-cell {
  color: #9a572f;
  font-weight: 700;
}

.strong-cell {
  color: #292822;
  font-weight: 650;
}

.score-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 108px;
}

.score-cell > span:last-child {
  font-size: 12.5px;
  font-weight: 650;
  color: #4c483f;
}

.score-bar {
  display: block;
  width: 58px;
  height: 7px;
  overflow: hidden;
  border-radius: 999px;
  background: #eee8de;
}

.score-bar i {
  display: block;
  height: 100%;
  border-radius: 999px;
}

.score-bar i.low { background: #78916a; }
.score-bar i.medium { background: #d99a36; }
.score-bar i.high { background: #c94b3c; }

.risk-badge {
  padding: 5px 9px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 700;
}

.risk-badge.high { background: #f5e1dc; color: #b34b3f; }
.risk-badge.medium { background: #f5ecd7; color: #a47723; }
.risk-badge.low { background: #e7eddf; color: #567b59; }

.prediction-badge {
  padding: 5px 9px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 650;
}

.prediction-badge.normal { background: #eef3e9; color: #567b59; }
.prediction-badge.suspicious { background: #fae9e4; color: #b34b3f; }

.vendor-check {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}

.vendor-check.registered { background: #e7eddf; color: #4b6a4d; }
.vendor-check.unknown { background: #f5e1dc; color: #a8483d; }

.indicator-list {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
  max-width: 260px;
}

.indicator-chip {
  padding: 4px 8px;
  border: 1px solid #eadfd0;
  border-radius: 999px;
  background: #faf6ee;
  color: #8a6a4c;
  font-size: 11.5px;
}

.muted-cell {
  color: #a8a196;
  font-size: 12.5px;
}

.empty-row {
  padding: 28px 14px;
  color: #918b80;
  text-align: center;
  font-size: 13.5px;
}

.issue-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  margin-top: 16px;
}

.issue-group h3 {
  display: flex;
  align-items: center;
  gap: 7px;
  margin: 0 0 10px;
  font-size: 14px;
}

.issue-group ul {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 240px;
  margin: 0;
  padding: 0;
  overflow-y: auto;
  list-style: none;
}

.issue-group li {
  display: flex;
  gap: 9px;
  padding: 10px 12px;
  border-radius: 9px;
  background: #f7f3eb;
  color: #6e695f;
  font-size: 12.5px;
  line-height: 1.5;
}

.issue-row {
  flex: 0 0 auto;
  color: #a45c32;
  font-weight: 700;
}

.report-footnote {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: 0 4px;
  color: #918b80;
  font-size: 12.5px;
}

.spin {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 1180px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1000px) {
  .upload-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 700px) {
  .page-head h1 {
    font-size: 29px;
  }

  .upload-card,
  .risk-card,
  .table-card,
  .issues-card,
  .how-card,
  .required-card {
    padding: 17px;
  }

  .dropzone {
    min-height: 250px;
    padding: 30px 18px;
  }

  .summary-grid,
  .issue-grid {
    grid-template-columns: 1fr;
  }

  .upload-actions,
  .report-actions {
    justify-content: stretch;
  }

  .upload-actions > *,
  .report-actions > * {
    flex: 1;
  }

  .report-head {
    align-items: flex-start;
  }
}
</style>
