
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  AlertTriangle,
  Ban,
  Building2,
  CheckCircle2,
  CircleSlash,
  Loader2,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-vue-next'

import { apiErrorMessage, isUnauthorized } from '../services/api'
import {
  createVendor,
  deleteVendor,
  fetchVendors,
  updateVendor,
  verifyVendor,
} from '../services/vendors'
import { useAuthStore } from '../stores/auth'
import type {
  Vendor,
  VendorInput,
  VendorStatus,
  VendorVerification,
} from '../services/types'

const auth = useAuthStore()

const vendors = ref<Vendor[]>([])
const statusCounts = ref<Record<VendorStatus, number>>({
  active: 0,
  inactive: 0,
  blocked: 0,
})

const loading = ref(true)
const loadError = ref<string | null>(null)
const notice = ref<string | null>(null)
const noticeTone = ref<'success' | 'error'>('success')

const search = ref('')
const statusFilter = ref<'all' | VendorStatus>('all')

const formOpen = ref(false)
const editingVendor = ref<Vendor | null>(null)
const formError = ref<string | null>(null)
const saving = ref(false)

const form = reactive({
  vendor_name: '',
  email: '',
  tax_number: '',
  status: 'active' as VendorStatus,
  notes: '',
})

const verifyForm = reactive({
  vendor_name: '',
  tax_number: '',
  email: '',
})

const verification = ref<VendorVerification | null>(null)
const verifyError = ref<string | null>(null)
const verifying = ref(false)

const statusOptions: { value: VendorStatus; label: string }[] = [
  { value: 'active', label: 'Active — trusted' },
  { value: 'inactive', label: 'Inactive — review' },
  { value: 'blocked', label: 'Blocked — do not pay' },
]

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

let noticeTimer: ReturnType<typeof setTimeout> | undefined

const totalVendors = computed(
  () =>
    statusCounts.value.active +
    statusCounts.value.inactive +
    statusCounts.value.blocked,
)

const stats = computed(() => [
  {
    label: 'Registered vendors',
    value: totalVendors.value,
    note: 'Available to invoice verification',
    tone: 'neutral',
    icon: Building2,
  },
  {
    label: 'Active',
    value: statusCounts.value.active,
    note: 'Trusted suppliers',
    tone: 'success',
    icon: CheckCircle2,
  },
  {
    label: 'Inactive',
    value: statusCounts.value.inactive,
    note: 'Flagged for review',
    tone: 'warning',
    icon: CircleSlash,
  },
  {
    label: 'Blocked',
    value: statusCounts.value.blocked,
    note: 'Invoices raise a warning',
    tone: 'danger',
    icon: Ban,
  },
])

const filteredVendors = computed(() => {
  const term = search.value.trim().toLowerCase()

  return vendors.value.filter((vendor) => {
    if (statusFilter.value !== 'all' && vendor.status !== statusFilter.value) {
      return false
    }

    if (!term) return true

    return [vendor.vendor_name, vendor.email, vendor.tax_number].some((value) =>
      (value ?? '').toLowerCase().includes(term),
    )
  })
})

const verifySummary = computed(() => {
  const result = verification.value

  if (!result) return null

  if (!result.registered) {
    return {
      title: 'Not in the vendor registry',
      detail:
        'Invoices from this vendor will be flagged as unregistered during verification.',
      tone: 'unknown',
    }
  }

  const matched = result.matched_on
    ? `Matched by ${result.matched_on.replace('_', ' ')}`
    : 'Registered'

  return {
    title: result.is_trusted
      ? 'Registered and active'
      : `Registered but ${result.status ?? 'unavailable'}`,
    detail: matched,
    tone: result.is_trusted ? 'trusted' : 'caution',
  }
})

function showNotice(
  message: string,
  tone: 'success' | 'error' = 'success',
): void {
  notice.value = message
  noticeTone.value = tone

  if (noticeTimer) clearTimeout(noticeTimer)

  noticeTimer = setTimeout(() => {
    notice.value = null
  }, 4500)
}

function handleAuthError(error: unknown): boolean {
  if (isUnauthorized(error)) {
    auth.logout()
    return true
  }

  return false
}

async function loadVendors(): Promise<void> {
  loading.value = true
  loadError.value = null

  try {
    const data = await fetchVendors({ limit: 500 })
    vendors.value = data.items
    statusCounts.value = data.status_counts
  } catch (error) {
    if (handleAuthError(error)) return

    loadError.value = apiErrorMessage(error)
  } finally {
    loading.value = false
  }
}

onMounted(loadVendors)

function statusLabel(status: VendorStatus): string {
  return status.charAt(0).toUpperCase() + status.slice(1)
}

function formatDate(value: string): string {
  const parsed = new Date(value)

  return Number.isNaN(parsed.getTime()) ? '—' : dateFormatter.format(parsed)
}

function openCreate(): void {
  editingVendor.value = null
  Object.assign(form, {
    vendor_name: '',
    email: '',
    tax_number: '',
    status: 'active',
    notes: '',
  })
  formError.value = null
  formOpen.value = true
}

function openEdit(vendor: Vendor): void {
  editingVendor.value = vendor
  Object.assign(form, {
    vendor_name: vendor.vendor_name,
    email: vendor.email ?? '',
    tax_number: vendor.tax_number ?? '',
    status: vendor.status,
    notes: vendor.notes ?? '',
  })
  formError.value = null
  formOpen.value = true
}

function closeForm(): void {
  if (saving.value) return

  formOpen.value = false
  formError.value = null
}

async function saveVendor(): Promise<void> {
  if (saving.value) return

  formError.value = null

  const payload: VendorInput = {
    vendor_name: form.vendor_name.trim(),
    email: form.email.trim() || null,
    tax_number: form.tax_number.trim() || null,
    status: form.status,
    notes: form.notes.trim() || null,
  }

  if (payload.vendor_name.length < 2) {
    formError.value = 'Enter the registered vendor name.'
    return
  }

  saving.value = true

  try {
    if (editingVendor.value) {
      await updateVendor(editingVendor.value.id, payload)
      showNotice(`${payload.vendor_name} was updated.`)
    } else {
      await createVendor(payload)
      showNotice(
        `${payload.vendor_name} is registered and can now be verified during invoice scoring.`,
      )
    }

    formOpen.value = false
    await loadVendors()
  } catch (error) {
    if (handleAuthError(error)) return

    formError.value = apiErrorMessage(error)
  } finally {
    saving.value = false
  }
}

async function toggleStatus(vendor: Vendor): Promise<void> {
  const next: VendorStatus = vendor.status === 'active' ? 'inactive' : 'active'

  try {
    await updateVendor(vendor.id, { status: next })
    showNotice(`${vendor.vendor_name} is now ${next}.`)
    await loadVendors()
  } catch (error) {
    if (handleAuthError(error)) return

    showNotice(apiErrorMessage(error), 'error')
  }
}

async function removeVendor(vendor: Vendor): Promise<void> {
  const confirmed = window.confirm(
    `Remove ${vendor.vendor_name} from the registry? Invoices from this vendor will be flagged as unregistered.`,
  )

  if (!confirmed) return

  try {
    await deleteVendor(vendor.id)
    showNotice(`${vendor.vendor_name} was removed from the registry.`)
    await loadVendors()
  } catch (error) {
    if (handleAuthError(error)) return

    showNotice(apiErrorMessage(error), 'error')
  }
}

async function runVerification(): Promise<void> {
  if (verifying.value) return

  verifyError.value = null
  verification.value = null

  const lookup = {
    vendor_name: verifyForm.vendor_name.trim(),
    tax_number: verifyForm.tax_number.trim(),
    email: verifyForm.email.trim(),
  }

  if (!lookup.vendor_name && !lookup.tax_number && !lookup.email) {
    verifyError.value = 'Enter a vendor name, tax number or email to verify.'
    return
  }

  verifying.value = true

  try {
    verification.value = await verifyVendor({
      vendor_name: lookup.vendor_name || undefined,
      tax_number: lookup.tax_number || undefined,
      email: lookup.email || undefined,
    })
  } catch (error) {
    if (handleAuthError(error)) return

    verifyError.value = apiErrorMessage(error)
  } finally {
    verifying.value = false
  }
}
</script>

<template>
  <div class="vendors-view">
    <header class="page-head">
      <div>
        <span class="eyebrow">VENDOR REGISTRY</span>
        <h1>Vendors</h1>
        <p>
          Register approved suppliers so invoice verification can flag unknown,
          inactive or blocked vendors before payment.
        </p>
      </div>

      <div class="head-actions">
        <button
          class="ghost-button"
          type="button"
          :disabled="loading"
          @click="loadVendors"
        >
          <RefreshCw :size="16" :class="{ spin: loading }" />
          Refresh
        </button>
        <button class="primary-button" type="button" @click="openCreate">
          <Plus :size="17" />
          Add vendor
        </button>
      </div>
    </header>

    <div v-if="notice" class="alert" :class="noticeTone" role="status">
      <CheckCircle2 v-if="noticeTone === 'success'" :size="18" />
      <AlertTriangle v-else :size="18" />
      <span>{{ notice }}</span>
      <button type="button" class="alert-close" @click="notice = null">
        <X :size="15" />
      </button>
    </div>

    <div v-if="loadError" class="alert error" role="alert">
      <AlertTriangle :size="18" />
      <span>{{ loadError }}</span>
      <button type="button" class="ghost-button small" @click="loadVendors">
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

    <div class="vendors-grid">
      <section class="card list-card">
        <div class="section-heading">
          <div>
            <h2>Registered vendors</h2>
            <p>
              {{ filteredVendors.length }} of {{ vendors.length }} vendor{{
                vendors.length === 1 ? '' : 's'
              }}
              shown
            </p>
          </div>
          <span class="section-badge">Verification source</span>
        </div>

        <div class="toolbar">
          <label class="search-field">
            <Search :size="16" />
            <input
              v-model="search"
              type="search"
              placeholder="Search name, email or tax number…"
            />
          </label>

          <select v-model="statusFilter" class="status-filter">
            <option value="all">All statuses</option>
            <option value="active">Active</option>
            <option value="inactive">Inactive</option>
            <option value="blocked">Blocked</option>
          </select>
        </div>

        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Vendor</th>
                <th>Tax number</th>
                <th>Status</th>
                <th>Registered</th>
                <th class="actions-head">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loading">
                <td colspan="5" class="empty-row">
                  <Loader2 :size="17" class="spin" />
                  Loading vendor registry…
                </td>
              </tr>

              <tr v-else-if="filteredVendors.length === 0">
                <td colspan="5" class="empty-row">
                  <Building2 :size="18" />
                  {{
                    vendors.length === 0
                      ? 'No vendors registered yet. Add your first vendor to enable verification.'
                      : 'No vendors match this search.'
                  }}
                </td>
              </tr>

              <tr v-for="vendor in filteredVendors" :key="vendor.id">
                <td>
                  <div class="vendor-cell">
                    <span class="vendor-avatar">
                      {{ vendor.vendor_name.charAt(0).toUpperCase() }}
                    </span>
                    <div>
                      <strong>{{ vendor.vendor_name }}</strong>
                      <small>{{ vendor.email ?? 'No email on record' }}</small>
                    </div>
                  </div>
                </td>
                <td>
                  <code v-if="vendor.tax_number" class="tax-code">
                    {{ vendor.tax_number }}
                  </code>
                  <span v-else class="muted-cell">—</span>
                </td>
                <td>
                  <span class="status-badge" :class="vendor.status">
                    {{ statusLabel(vendor.status) }}
                  </span>
                </td>
                <td class="muted-cell">{{ formatDate(vendor.created_at) }}</td>
                <td>
                  <div class="row-actions">
                    <button
                      type="button"
                      class="icon-button"
                      :title="
                        vendor.status === 'active'
                          ? 'Mark as inactive'
                          : 'Mark as active'
                      "
                      @click="toggleStatus(vendor)"
                    >
                      <CircleSlash v-if="vendor.status === 'active'" :size="16" />
                      <CheckCircle2 v-else :size="16" />
                    </button>
                    <button
                      type="button"
                      class="icon-button"
                      title="Edit vendor"
                      @click="openEdit(vendor)"
                    >
                      <Pencil :size="16" />
                    </button>
                    <button
                      type="button"
                      class="icon-button danger"
                      title="Remove vendor"
                      @click="removeVendor(vendor)"
                    >
                      <Trash2 :size="16" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <aside class="side-stack">
        <section class="card verify-card">
          <div class="section-heading compact">
            <div>
              <h2>Verify a vendor</h2>
              <p>Run the same registry check used when an invoice is scored.</p>
            </div>
            <ShieldCheck :size="20" class="shield-icon" />
          </div>

          <form class="verify-form" @submit.prevent="runVerification">
            <label>
              <span>Vendor name</span>
              <input
                v-model="verifyForm.vendor_name"
                type="text"
                placeholder="Acme Supplies Ltd"
              />
            </label>
            <label>
              <span>Tax number</span>
              <input
                v-model="verifyForm.tax_number"
                type="text"
                placeholder="TAX-12345"
              />
            </label>
            <label>
              <span>Email</span>
              <input
                v-model="verifyForm.email"
                type="email"
                placeholder="accounts@vendor.example"
              />
            </label>

            <p class="hint">
              Any one field is enough. A name match is the strongest signal.
            </p>

            <p v-if="verifyError" class="inline-error">{{ verifyError }}</p>

            <button
              class="primary-button full"
              type="submit"
              :disabled="verifying"
            >
              <Loader2 v-if="verifying" :size="16" class="spin" />
              <ShieldCheck v-else :size="16" />
              {{ verifying ? 'Checking…' : 'Check registry' }}
            </button>
          </form>

          <div
            v-if="verification && verifySummary"
            class="verify-result"
            :class="verifySummary.tone"
          >
            <div class="verify-result-head">
              <ShieldCheck
                v-if="verification.registered"
                :size="18"
              />
              <ShieldAlert v-else :size="18" />
              <div>
                <strong>{{ verifySummary.title }}</strong>
                <small>{{ verifySummary.detail }}</small>
              </div>
              <span
                v-if="verification.status"
                class="status-badge"
                :class="verification.status"
              >
                {{ statusLabel(verification.status) }}
              </span>
            </div>

            <div v-if="verification.vendor" class="verify-vendor">
              <strong>{{ verification.vendor.vendor_name }}</strong>
              <span>{{ verification.vendor.email ?? 'No email on record' }}</span>
              <span>{{ verification.vendor.tax_number ?? 'No tax number' }}</span>
            </div>

            <ul v-if="verification.indicators.length" class="indicator-list">
              <li
                v-for="indicator in verification.indicators"
                :key="indicator"
                class="indicator-chip"
              >
                {{ indicator }}
              </li>
            </ul>
          </div>
        </section>

        <section class="card how-card">
          <h2>How verification works</h2>
          <ol class="steps">
            <li>
              <span class="step-number">1</span>
              <div>
                <strong>Register the supplier</strong>
                <p>Add the vendor name, tax number and email once.</p>
              </div>
            </li>
            <li>
              <span class="step-number">2</span>
              <div>
                <strong>Upload or score invoices</strong>
                <p>
                  Every invoice is matched against the registry by name, tax
                  number or email.
                </p>
              </div>
            </li>
            <li>
              <span class="step-number">3</span>
              <div>
                <strong>Review the flags</strong>
                <p>
                  Unknown, inactive or blocked vendors add a risk indicator to
                  the model result.
                </p>
              </div>
            </li>
          </ol>
        </section>
      </aside>
    </div>

    <div
      v-if="formOpen"
      class="modal-backdrop"
      role="dialog"
      aria-modal="true"
      @click.self="closeForm"
    >
      <div class="modal">
        <header class="modal-head">
          <div>
            <span class="eyebrow">
              {{ editingVendor ? 'EDIT VENDOR' : 'NEW VENDOR' }}
            </span>
            <h2>
              {{ editingVendor ? 'Update vendor details' : 'Add a vendor' }}
            </h2>
            <p>
              Registered vendors are checked during invoice scoring and shown as
              an additional risk indicator when they are missing or blocked.
            </p>
          </div>
          <button
            type="button"
            class="icon-button"
            aria-label="Close"
            @click="closeForm"
          >
            <X :size="18" />
          </button>
        </header>

        <form class="vendor-form" @submit.prevent="saveVendor">
          <label class="full">
            <span>Vendor name *</span>
            <input
              v-model="form.vendor_name"
              type="text"
              placeholder="Acme Supplies Ltd"
              minlength="2"
              maxlength="150"
              required
            />
          </label>

          <label>
            <span>Email</span>
            <input
              v-model="form.email"
              type="email"
              placeholder="accounts@vendor.example"
            />
          </label>

          <label>
            <span>Tax number</span>
            <input
              v-model="form.tax_number"
              type="text"
              placeholder="TAX-12345"
              maxlength="100"
            />
          </label>

          <label>
            <span>Status</span>
            <select v-model="form.status">
              <option
                v-for="option in statusOptions"
                :key="option.value"
                :value="option.value"
              >
                {{ option.label }}
              </option>
            </select>
          </label>

          <label class="full">
            <span>Notes</span>
            <textarea
              v-model="form.notes"
              rows="2"
              maxlength="1000"
              placeholder="Contract reference, payment terms or review notes…"
            ></textarea>
          </label>

          <p v-if="formError" class="inline-error full">{{ formError }}</p>

          <div class="modal-actions full">
            <button type="button" class="ghost-button" @click="closeForm">
              Cancel
            </button>
            <button type="submit" class="primary-button" :disabled="saving">
              <Loader2 v-if="saving" :size="16" class="spin" />
              <Plus v-else-if="!editingVendor" :size="16" />
              <CheckCircle2 v-else :size="16" />
              {{
                saving
                  ? 'Saving…'
                  : editingVendor
                    ? 'Save changes'
                    : 'Register vendor'
              }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.vendors-view {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
}

.eyebrow {
  color: var(--accent-strong);
  font-size: 11px;
  font-weight: 750;
  letter-spacing: 1.8px;
}

.page-head h1 {
  margin: 7px 0 8px;
  font-size: 34px;
  letter-spacing: -1.4px;
}

.page-head p {
  max-width: 640px;
  margin: 0;
  color: var(--text-muted);
  font-size: 14px;
  line-height: 1.65;
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card {
  border: 1px solid var(--border);
  border-radius: 14px;
  background: var(--surface);
}

.primary-button,
.ghost-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 11px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 650;
  transition: 0.2s ease;
}

.primary-button {
  border: 0;
  background: var(--accent);
  color: white;
}

.primary-button:hover:not(:disabled) {
  background: var(--accent-hover);
  transform: translateY(-1px);
}

.primary-button:disabled,
.ghost-button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.ghost-button {
  border: 1px solid var(--border-strong);
  background: transparent;
  color: var(--text-muted);
}

.ghost-button:hover:not(:disabled) {
  background: var(--surface-hover);
}

.ghost-button.small {
  padding: 6px 10px;
  font-size: 12px;
}

.primary-button.full {
  width: 100%;
}

.alert {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 9px;
  font-size: 13px;
}

.alert.success {
  border: 1px solid var(--success-border);
  background: var(--success-soft-strong);
  color: var(--success-soft-text);
}

.alert.error {
  border: 1px solid var(--danger-border);
  background: var(--danger-soft-strong);
  color: var(--danger-soft-text);
}

.alert-close {
  display: grid;
  place-items: center;
  margin-left: auto;
  padding: 3px;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: inherit;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.stat-card {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 17px;
}

.stat-icon {
  display: grid;
  place-items: center;
  flex: 0 0 38px;
  height: 38px;
  border-radius: 10px;
}

.stat-icon.neutral { background: var(--accent-soft); color: var(--accent-strong); }
.stat-icon.success { background: var(--success-soft); color: var(--success); }
.stat-icon.warning { background: var(--warning-soft); color: var(--warning-soft-text); }
.stat-icon.danger { background: var(--danger-soft); color: var(--danger-strong); }

.stat-card > div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.stat-label {
  color: var(--text-muted);
  font-size: 12.5px;
}

.stat-value {
  font-size: 26px;
  letter-spacing: -0.8px;
  line-height: 1.2;
}

.stat-card small {
  color: var(--text-faint);
  font-size: 11.5px;
}

.vendors-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 344px;
  align-items: start;
  gap: 18px;
}

.list-card,
.verify-card,
.how-card {
  padding: 20px;
}

.section-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.section-heading.compact {
  margin-bottom: 14px;
}

.section-heading h2,
.how-card h2 {
  margin: 0 0 5px;
  font-size: 17px;
  letter-spacing: -0.4px;
}

.section-heading p,
.how-card p {
  margin: 0;
  color: var(--text-muted);
  font-size: 12.5px;
  line-height: 1.6;
}

.section-badge {
  padding: 5px 9px;
  border-radius: 999px;
  background: var(--accent-soft-strong);
  color: var(--accent-soft-text);
  font-size: 10.5px;
  font-weight: 700;
  white-space: nowrap;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}

.search-field {
  display: flex;
  align-items: center;
  flex: 1;
  gap: 8px;
  padding: 9px 11px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text-subtle);
}

.search-field input {
  width: 100%;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 13px;
}

.status-filter,
.vendor-form select {
  padding: 9px 11px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text-strong);
  font-size: 12.5px;
  outline: none;
}

.table-scroll {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  min-width: 640px;
}

th {
  padding: 0 12px 10px;
  border-bottom: 1px solid var(--border);
  color: var(--text-faint);
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 0.9px;
  text-align: left;
  text-transform: uppercase;
}

td {
  padding: 13px 12px;
  border-bottom: 1px solid var(--border-soft);
  font-size: 13px;
  vertical-align: middle;
}

tbody tr:last-child td {
  border-bottom: 0;
}

tbody tr:hover td {
  background: var(--surface-sunken);
}

.actions-head {
  text-align: right;
}

.vendor-cell {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.vendor-avatar {
  display: grid;
  place-items: center;
  flex: 0 0 34px;
  height: 34px;
  border-radius: 9px;
  background: var(--accent-soft-strong);
  color: var(--accent-soft-text);
  font-size: 13px;
  font-weight: 750;
}

.vendor-cell div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.vendor-cell strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
}

.vendor-cell small {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-faint);
  font-size: 11.5px;
}

.tax-code {
  padding: 3px 7px;
  border-radius: 5px;
  background: var(--surface-tint);
  color: var(--text-muted);
  font-size: 11.5px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.status-badge.active {
  background: var(--success-soft);
  color: var(--success-strong);
}

.status-badge.inactive {
  background: var(--warning-soft);
  color: var(--warning-soft-text);
}

.status-badge.blocked {
  background: var(--danger-soft);
  color: var(--danger-soft-text);
}

.muted-cell {
  color: var(--text-faint);
  font-size: 12px;
}

.row-actions {
  display: flex;
  justify-content: flex-end;
  gap: 4px;
}

.icon-button {
  display: grid;
  place-items: center;
  padding: 6px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: var(--text-subtle);
  transition: 0.15s;
}

.icon-button:hover {
  border-color: var(--border-strong);
  background: var(--surface-hover);
  color: var(--text-strong);
}

.icon-button.danger:hover {
  border-color: var(--danger-border);
  background: var(--danger-soft-strong);
  color: var(--danger-soft-text);
}

.empty-row {
  padding: 36px 12px;
  color: var(--text-faint);
  font-size: 13px;
  text-align: center;
}

.empty-row svg {
  margin-right: 6px;
  vertical-align: -3px;
}

.side-stack {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.shield-icon {
  color: var(--accent-strong);
}

.verify-form,
.vendor-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.verify-form label,
.vendor-form label {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.verify-form label > span,
.vendor-form label > span {
  color: var(--text-muted);
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.verify-form input,
.vendor-form input,
.vendor-form textarea {
  width: 100%;
  padding: 10px 11px;
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  background: var(--surface);
  color: var(--text-strong);
  font-size: 12.5px;
  outline: none;
  resize: vertical;
  transition: 0.2s;
}

.verify-form input:focus,
.vendor-form input:focus,
.vendor-form textarea:focus,
.status-filter:focus,
.vendor-form select:focus {
  border-color: var(--accent-border);
  box-shadow: 0 0 0 3px var(--ring);
}

.hint {
  margin: 0;
  color: var(--text-faint);
  font-size: 11px;
  line-height: 1.5;
}

.inline-error {
  margin: 0;
  padding: 9px 11px;
  border: 1px solid var(--danger-border);
  border-radius: 7px;
  background: var(--danger-soft-strong);
  color: var(--danger-soft-text);
  font-size: 11.5px;
  line-height: 1.5;
}

.verify-result {
  margin-top: 14px;
  padding: 13px;
  border: 1px solid var(--border-strong);
  border-radius: 10px;
  background: var(--surface-sunken);
}

.verify-result.trusted {
  border-color: var(--success-border);
  background: var(--success-soft-strong);
}

.verify-result.caution {
  border-color: var(--warning-border);
  background: var(--warning-soft);
}

.verify-result.unknown {
  border-color: var(--danger-border);
  background: var(--danger-soft-strong);
}

.verify-result-head {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.verify-result-head > div {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
}

.verify-result-head strong {
  font-size: 13px;
}

.verify-result-head small {
  color: var(--text-subtle);
  font-size: 11.5px;
}

.verify-vendor {
  display: flex;
  flex-direction: column;
  gap: 3px;
  margin-top: 11px;
  padding-top: 11px;
  border-top: 1px solid var(--border-soft);
  font-size: 12px;
  color: var(--text-muted);
}

.verify-vendor strong {
  color: var(--text-strong);
  font-size: 12.5px;
}

.indicator-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 11px 0 0;
  padding: 0;
  list-style: none;
}

.indicator-chip {
  padding: 4px 8px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-soft-text);
  font-size: 10.5px;
  font-weight: 650;
}

.steps {
  display: flex;
  flex-direction: column;
  gap: 14px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.steps li {
  display: flex;
  gap: 11px;
}

.step-number {
  display: grid;
  place-items: center;
  flex: 0 0 26px;
  height: 26px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--accent-strong);
  font-size: 11px;
  font-weight: 750;
}

.steps strong {
  font-size: 12.5px;
}

.steps p {
  margin: 3px 0 0;
}

.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 60;
  display: grid;
  place-items: center;
  padding: 20px;
  background: var(--overlay);
}

.modal {
  width: min(620px, 100%);
  max-height: calc(100vh - 40px);
  overflow-y: auto;
  padding: 24px;
  border-radius: 16px;
  background: var(--surface);
  box-shadow: 0 30px 80px var(--shadow-strong);
}

.modal-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 20px;
}

.modal-head h2 {
  margin: 6px 0 6px;
  font-size: 23px;
  letter-spacing: -0.9px;
}

.modal-head p {
  margin: 0;
  color: var(--text-muted);
  font-size: 12.5px;
  line-height: 1.6;
}

.vendor-form {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.vendor-form .full,
.modal-actions.full {
  grid-column: 1 / -1;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 4px;
}

.spin {
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 1160px) {
  .vendors-grid {
    grid-template-columns: 1fr;
  }

  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 700px) {
  .page-head {
    flex-direction: column;
  }

  .page-head h1 {
    font-size: 29px;
  }

  .head-actions {
    width: 100%;
  }

  .head-actions > * {
    flex: 1;
  }

  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .stats-grid {
    grid-template-columns: 1fr 1fr;
  }

  .vendor-form {
    grid-template-columns: 1fr;
  }
}
</style>
