<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Building2,
  Check,
  ChevronRight,
  Globe2,
  Loader2,
  LockKeyhole,
  Mail,
  ShieldCheck,
  UserRound,
} from 'lucide-vue-next'

import { useAuthStore } from '../stores/auth'
import type { CompanyOnboardPayload } from '../services/types'

const router = useRouter()
const auth = useAuthStore()

const step = ref(1)
const submitting = ref(false)

const industries = [
  'Accounting & finance',
  'Construction',
  'Education',
  'Energy & utilities',
  'Financial services',
  'Government',
  'Healthcare',
  'Logistics & transport',
  'Manufacturing',
  'Professional services',
  'Retail & e-commerce',
  'Technology',
  'Other',
]

const commonCountries = [
  'Kenya',
  'Nigeria',
  'Ghana',
  'South Africa',
  'Uganda',
  'Tanzania',
  'Rwanda',
  'Egypt',
  'Pakistan',
  'India',
  'United Arab Emirates',
  'Saudi Arabia',
  'United Kingdom',
  'United States',
  'Canada',
  'Australia',
]

const allCountries = [
  'Afghanistan',
  'Albania',
  'Algeria',
  'Andorra',
  'Angola',
  'Antigua and Barbuda',
  'Argentina',
  'Armenia',
  'Australia',
  'Austria',
  'Azerbaijan',
  'Bahamas',
  'Bahrain',
  'Bangladesh',
  'Barbados',
  'Belarus',
  'Belgium',
  'Belize',
  'Benin',
  'Bhutan',
  'Bolivia',
  'Bosnia and Herzegovina',
  'Botswana',
  'Brazil',
  'Brunei',
  'Bulgaria',
  'Burkina Faso',
  'Burundi',
  'Cabo Verde',
  'Cambodia',
  'Cameroon',
  'Canada',
  'Central African Republic',
  'Chad',
  'Chile',
  'China',
  'Colombia',
  'Comoros',
  'Congo',
  'Costa Rica',
  "Côte d'Ivoire",
  'Croatia',
  'Cuba',
  'Cyprus',
  'Czechia',
  'Democratic Republic of the Congo',
  'Denmark',
  'Djibouti',
  'Dominica',
  'Dominican Republic',
  'Ecuador',
  'Egypt',
  'El Salvador',
  'Equatorial Guinea',
  'Eritrea',
  'Estonia',
  'Eswatini',
  'Ethiopia',
  'Fiji',
  'Finland',
  'France',
  'Gabon',
  'Gambia',
  'Georgia',
  'Germany',
  'Ghana',
  'Greece',
  'Grenada',
  'Guatemala',
  'Guinea',
  'Guinea-Bissau',
  'Guyana',
  'Haiti',
  'Honduras',
  'Hungary',
  'Iceland',
  'India',
  'Indonesia',
  'Iran',
  'Iraq',
  'Ireland',
  'Israel',
  'Italy',
  'Jamaica',
  'Japan',
  'Jordan',
  'Kazakhstan',
  'Kenya',
  'Kiribati',
  'Kuwait',
  'Kyrgyzstan',
  'Laos',
  'Latvia',
  'Lebanon',
  'Lesotho',
  'Liberia',
  'Libya',
  'Liechtenstein',
  'Lithuania',
  'Luxembourg',
  'Madagascar',
  'Malawi',
  'Malaysia',
  'Maldives',
  'Mali',
  'Malta',
  'Marshall Islands',
  'Mauritania',
  'Mauritius',
  'Mexico',
  'Micronesia',
  'Moldova',
  'Monaco',
  'Mongolia',
  'Montenegro',
  'Morocco',
  'Mozambique',
  'Myanmar',
  'Namibia',
  'Nauru',
  'Nepal',
  'Netherlands',
  'New Zealand',
  'Nicaragua',
  'Niger',
  'Nigeria',
  'North Korea',
  'North Macedonia',
  'Norway',
  'Oman',
  'Pakistan',
  'Palau',
  'Palestine',
  'Panama',
  'Papua New Guinea',
  'Paraguay',
  'Peru',
  'Philippines',
  'Poland',
  'Portugal',
  'Qatar',
  'Romania',
  'Russia',
  'Rwanda',
  'Saint Kitts and Nevis',
  'Saint Lucia',
  'Saint Vincent and the Grenadines',
  'Samoa',
  'San Marino',
  'São Tomé and Príncipe',
  'Saudi Arabia',
  'Senegal',
  'Serbia',
  'Seychelles',
  'Sierra Leone',
  'Singapore',
  'Slovakia',
  'Slovenia',
  'Solomon Islands',
  'Somalia',
  'South Africa',
  'South Korea',
  'South Sudan',
  'Spain',
  'Sri Lanka',
  'Sudan',
  'Suriname',
  'Sweden',
  'Switzerland',
  'Syria',
  'Taiwan',
  'Tajikistan',
  'Tanzania',
  'Thailand',
  'Timor-Leste',
  'Togo',
  'Tonga',
  'Trinidad and Tobago',
  'Tunisia',
  'Turkey',
  'Turkmenistan',
  'Tuvalu',
  'Uganda',
  'Ukraine',
  'United Arab Emirates',
  'United Kingdom',
  'United States',
  'Uruguay',
  'Uzbekistan',
  'Vanuatu',
  'Vatican City',
  'Venezuela',
  'Vietnam',
  'Yemen',
  'Zambia',
  'Zimbabwe',
]

// The common list sits at the top of the dropdown, so keep it out of the
// alphabetical list to avoid duplicate entries.
const otherCountries = allCountries.filter(
  (country) => !commonCountries.includes(country),
)

const invoiceVolumes = [
  '1-100',
  '101-500',
  '501-1,000',
  '1,001-5,000',
  '5,000+',
]

const form = reactive({
  company_name: '',
  industry: '',
  website: '',
  country: 'Kenya',
  monthly_invoice_volume: '',
  registration_number: '',
  tax_number: '',
  address: '',
  contact_name: '',
  email: '',
  phone: '',
  password: '',
  confirm_password: '',
  accepted: false,
})

const fieldErrors = reactive<Record<string, string>>({})

const steps = [
  { number: 1, label: 'Company profile' },
  { number: 2, label: 'Contact & security' },
]

const progress = computed(() => (step.value / steps.length) * 100)

function setErrors(errors: Record<string, string>): void {
  for (const key of Object.keys(fieldErrors)) {
    delete fieldErrors[key]
  }

  Object.assign(fieldErrors, errors)
}

function validateStepOne(): boolean {
  const errors: Record<string, string> = {}

  if (!form.company_name.trim()) {
    errors.company_name = 'Enter your company name.'
  }

  if (!form.industry) {
    errors.industry = 'Select your industry.'
  }

  if (!form.country) {
    errors.country = 'Select your country.'
  }

  setErrors(errors)
  return Object.keys(errors).length === 0
}

function validateStepTwo(): boolean {
  const errors: Record<string, string> = {}

  if (!form.contact_name.trim()) {
    errors.contact_name = 'Enter the account contact name.'
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    errors.email = 'Enter a valid company email address.'
  }

  if (form.password.length < 8) {
    errors.password = 'Use at least 8 characters.'
  } else if (!/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) {
    errors.password = 'Include at least one letter and one number.'
  }

  if (form.confirm_password !== form.password) {
    errors.confirm_password = 'Passwords do not match.'
  }

  if (!form.accepted) {
    errors.accepted = 'Please accept the terms to continue.'
  }

  setErrors(errors)
  return Object.keys(errors).length === 0
}

function nextStep(): void {
  if (validateStepOne()) {
    step.value = 2
  }
}

function previousStep(): void {
  auth.clearError()
  setErrors({})
  step.value = 1
}

function optional(value: string): string | null {
  const trimmed = value.trim()
  return trimmed || null
}

async function submit(): Promise<void> {
  if (submitting.value || !validateStepTwo()) return

  submitting.value = true

  const payload: CompanyOnboardPayload = {
    company_name: form.company_name.trim(),
    contact_name: form.contact_name.trim(),
    email: form.email.trim(),
    password: form.password,
    phone: optional(form.phone),
    website: optional(form.website),
    industry: optional(form.industry),
    registration_number: optional(form.registration_number),
    tax_number: optional(form.tax_number),
    country: optional(form.country),
    address: optional(form.address),
    monthly_invoice_volume: optional(form.monthly_invoice_volume),
  }

  const success = await auth.onboard(payload)

  submitting.value = false

  if (success) {
    router.push('/dashboard')
  }
}

onMounted(() => {
  auth.clearError()

  if (auth.isAuthenticated) {
    router.replace('/dashboard')
  }
})
</script>

<template>
  <div class="onboarding-page">
    <header class="onboarding-nav">
      <RouterLink to="/" class="brand">
        <span class="brand-mark">I</span>
        <span>Invoice<span class="brand-light"> Intelligence</span></span>
      </RouterLink>

      <div class="nav-links">
        <span>Already onboard?</span>
        <RouterLink to="/dashboard" class="nav-signin">Sign in</RouterLink>
      </div>
    </header>

    <main class="onboarding-main">
      <section class="onboarding-intro">
        <span class="eyebrow">COMPANY ONBOARDING</span>
        <h1>
          Set up your company's
          <span>invoice workspace.</span>
        </h1>
        <p>
          Create one account for your organisation. Your invoices, vendors and
          audit decisions stay private to your company.
        </p>

        <div class="intro-steps">
          <div
            v-for="item in steps"
            :key="item.number"
            class="intro-step"
            :class="{ active: step === item.number, done: step > item.number }"
          >
            <span class="intro-step-number">
              <Check v-if="step > item.number" :size="14" />
              <template v-else>{{ item.number }}</template>
            </span>
            <div>
              <strong>{{ item.label }}</strong>
              <small>
                {{
                  item.number === 1
                    ? 'Tell us about the business'
                    : 'Create the sign-in credentials'
                }}
              </small>
            </div>
          </div>
        </div>

        <div class="intro-assurance">
          <ShieldCheck :size="18" />
          <p>
            Company data is tenant-isolated. No other organisation can see your
            invoices or vendor registry.
          </p>
        </div>
      </section>

      <section class="onboarding-card">
        <div class="card-heading">
          <div>
            <span class="card-kicker">STEP {{ step }} OF {{ steps.length }}</span>
            <h2>
              {{
                step === 1 ? 'Company profile' : 'Contact & security'
              }}
            </h2>
          </div>
          <span class="step-chip">
            <Building2 v-if="step === 1" :size="15" />
            <LockKeyhole v-else :size="15" />
            {{ step === 1 ? 'About the company' : 'Account owner' }}
          </span>
        </div>

        <div class="progress-track">
          <span :style="{ width: `${progress}%` }"></span>
        </div>

        <form @submit.prevent="step === 1 ? nextStep() : submit()">
          <template v-if="step === 1">
            <label>
              <span>Company name <b>*</b></span>
              <input
                v-model="form.company_name"
                type="text"
                autocomplete="organization"
                placeholder="Acme Finance Ltd"
              />
              <small v-if="fieldErrors.company_name" class="field-error">
                {{ fieldErrors.company_name }}
              </small>
            </label>

            <div class="field-grid">
              <label>
                <span>Industry <b>*</b></span>
                <select v-model="form.industry">
                  <option value="" disabled>Select industry</option>
                  <option v-for="item in industries" :key="item" :value="item">
                    {{ item }}
                  </option>
                </select>
                <small v-if="fieldErrors.industry" class="field-error">
                  {{ fieldErrors.industry }}
                </small>
              </label>

              <label>
                <span>Country <b>*</b></span>
                <div class="input-with-icon">
                  <Globe2 :size="16" />
                  <select v-model="form.country">
                    <optgroup label="Common countries">
                      <option
                        v-for="item in commonCountries"
                        :key="`common-${item}`"
                        :value="item"
                      >
                        {{ item }}
                      </option>
                    </optgroup>
                    <optgroup label="All countries">
                      <option
                        v-for="item in otherCountries"
                        :key="`all-${item}`"
                        :value="item"
                      >
                        {{ item }}
                      </option>
                    </optgroup>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <small v-if="fieldErrors.country" class="field-error">
                  {{ fieldErrors.country }}
                </small>
                <small v-else class="field-hint">Sets your tax and invoice rules.</small>
              </label>
            </div>

            <div class="field-grid">
              <label>
                <span>Company registration no.</span>
                <input
                  v-model="form.registration_number"
                  type="text"
                  placeholder="e.g. CPR/2024/123456"
                />
              </label>

              <label>
                <span>Tax / VAT number</span>
                <input
                  v-model="form.tax_number"
                  type="text"
                  placeholder="e.g. P051234567X"
                />
              </label>
            </div>

            <div class="field-grid">
              <label>
                <span>Website</span>
                <input
                  v-model="form.website"
                  type="url"
                  placeholder="https://company.com"
                />
              </label>

              <label>
                <span>Monthly invoice volume</span>
                <select v-model="form.monthly_invoice_volume">
                  <option value="">Prefer not to say</option>
                  <option v-for="item in invoiceVolumes" :key="item" :value="item">
                    {{ item }} invoices
                  </option>
                </select>
              </label>
            </div>

            <label>
              <span>Registered address</span>
              <textarea
                v-model="form.address"
                rows="3"
                placeholder="Street, city, postal code"
              ></textarea>
            </label>

            <div class="form-actions">
              <span class="action-note">
                Takes about 2 minutes. No card required.
              </span>
              <button class="primary-button" type="submit">
                Continue <ArrowRight :size="16" />
              </button>
            </div>
          </template>

          <template v-else>
            <div class="summary-strip">
              <div>
                <small>COMPANY</small>
                <strong>{{ form.company_name || 'Your company' }}</strong>
              </div>
              <button type="button" @click="previousStep">
                Edit <ChevronRight :size="14" />
              </button>
            </div>

            <label>
              <span>Account contact name <b>*</b></span>
              <div class="input-with-icon">
                <UserRound :size="16" />
                <input
                  v-model="form.contact_name"
                  type="text"
                  autocomplete="name"
                  placeholder="Alex Auditor"
                />
              </div>
              <small v-if="fieldErrors.contact_name" class="field-error">
                {{ fieldErrors.contact_name }}
              </small>
            </label>

            <div class="field-grid">
              <label>
                <span>Company email <b>*</b></span>
                <div class="input-with-icon">
                  <Mail :size="16" />
                  <input
                    v-model="form.email"
                    type="email"
                    autocomplete="email"
                    placeholder="finance@company.com"
                  />
                </div>
                <small v-if="fieldErrors.email" class="field-error">
                  {{ fieldErrors.email }}
                </small>
              </label>

              <label>
                <span>Phone</span>
                <input
                  v-model="form.phone"
                  type="tel"
                  autocomplete="tel"
                  placeholder="+254 700 000 000"
                />
              </label>
            </div>

            <div class="field-grid">
              <label>
                <span>Password <b>*</b></span>
                <div class="input-with-icon">
                  <LockKeyhole :size="16" />
                  <input
                    v-model="form.password"
                    type="password"
                    autocomplete="new-password"
                    placeholder="At least 8 characters"
                  />
                </div>
                <small v-if="fieldErrors.password" class="field-error">
                  {{ fieldErrors.password }}
                </small>
                <small v-else class="field-hint">
                  At least one letter and one number.
                </small>
              </label>

              <label>
                <span>Confirm password <b>*</b></span>
                <div class="input-with-icon">
                  <LockKeyhole :size="16" />
                  <input
                    v-model="form.confirm_password"
                    type="password"
                    autocomplete="new-password"
                    placeholder="Repeat your password"
                  />
                </div>
                <small v-if="fieldErrors.confirm_password" class="field-error">
                  {{ fieldErrors.confirm_password }}
                </small>
              </label>
            </div>

            <label class="terms-row">
              <input v-model="form.accepted" type="checkbox" />
              <span>
                I confirm I am authorised to onboard this company and agree to
                the platform terms.
              </span>
            </label>
            <small v-if="fieldErrors.accepted" class="field-error">
              {{ fieldErrors.accepted }}
            </small>

            <p v-if="auth.error" class="auth-error">
              <AlertCircle :size="15" />
              {{ auth.error }}
            </p>

            <div class="form-actions">
              <button
                class="ghost-button"
                type="button"
                :disabled="submitting"
                @click="previousStep"
              >
                <ArrowLeft :size="16" /> Back
              </button>
              <button class="primary-button" type="submit" :disabled="submitting">
                <Loader2 v-if="submitting" :size="16" class="spin" />
                <ShieldCheck v-else :size="16" />
                {{ submitting ? 'Creating workspace…' : 'Create company account' }}
              </button>
            </div>
          </template>
        </form>

        <p class="card-foot">
          Already have a company account?
          <RouterLink to="/dashboard">Sign in instead</RouterLink>
        </p>
      </section>
    </main>
  </div>
</template>

<style scoped>
.onboarding-page {
  min-height: 100vh;
  background:
    radial-gradient(circle at 12% 8%, #f7e9dd 0, transparent 42%),
    radial-gradient(circle at 88% 92%, #e9eddf 0, transparent 42%),
    var(--cream);
}
.onboarding-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 82px;
  padding: 0 clamp(20px, 5vw, 70px);
  border-bottom: 1px solid #e5ddcf;
}
.brand {
  display: flex;
  align-items: center;
  gap: 11px;
  font-size: 17px;
  font-weight: 750;
  letter-spacing: -0.6px;
}
.brand-mark {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: var(--charcoal);
  color: var(--orange);
  font-size: 21px;
}
.brand-light {
  font-weight: 400;
}
.nav-links {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--muted);
  font-size: 12px;
}
.nav-signin {
  color: #b85e2c;
  font-weight: 700;
}
.onboarding-main {
  display: grid;
  grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.15fr);
  gap: clamp(30px, 6vw, 85px);
  max-width: 1280px;
  margin: 0 auto;
  padding: clamp(40px, 7vw, 85px) clamp(20px, 5vw, 55px) 70px;
  align-items: start;
}
.onboarding-intro {
  padding-top: 18px;
}
.eyebrow {
  color: #a45c32;
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 1.8px;
}
.onboarding-intro h1 {
  max-width: 520px;
  margin: 20px 0 20px;
  font-size: clamp(36px, 4.4vw, 58px);
  line-height: 1.06;
  letter-spacing: -2.6px;
}
.onboarding-intro h1 span {
  display: block;
  color: var(--orange);
}
.onboarding-intro > p {
  max-width: 460px;
  color: var(--muted);
  font-size: 14px;
  line-height: 1.9;
}
.intro-steps {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 34px 0 28px;
}
.intro-step {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  border: 1px solid #e5ddcf;
  border-radius: 11px;
  background: #faf7f0;
  opacity: 0.7;
  transition: 0.2s;
}
.intro-step.active {
  border-color: #e7a17a;
  background: #fdf6ee;
  opacity: 1;
  box-shadow: 0 10px 30px rgba(190, 110, 60, 0.08);
}
.intro-step.done {
  opacity: 1;
}
.intro-step-number {
  display: grid;
  place-items: center;
  width: 31px;
  height: 31px;
  flex: 0 0 auto;
  border-radius: 8px;
  background: #eee5d8;
  color: #8a6a4f;
  font-size: 12px;
  font-weight: 750;
}
.intro-step.active .intro-step-number {
  background: var(--orange);
  color: #fff;
}
.intro-step.done .intro-step-number {
  background: #e4ebd9;
  color: #5f7550;
}
.intro-step div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.intro-step strong {
  font-size: 13px;
}
.intro-step small {
  color: var(--muted);
  font-size: 11px;
}
.intro-assurance {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  max-width: 430px;
  padding: 16px;
  border: 1px solid #dfe4d3;
  border-radius: 11px;
  background: #f1f4e9;
  color: #5f6f4c;
}
.intro-assurance p {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.7;
}
.onboarding-card {
  padding: clamp(24px, 3.4vw, 36px);
  border: 1px solid #e5ddcf;
  border-radius: 16px;
  background: var(--off-white);
  box-shadow: 0 26px 70px rgba(25, 25, 22, 0.09);
}
.card-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}
.card-kicker {
  color: #a45c32;
  font-size: 9px;
  font-weight: 750;
  letter-spacing: 1.5px;
}
.card-heading h2 {
  margin: 9px 0 0;
  font-size: 25px;
  letter-spacing: -1px;
}
.step-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 10px;
  border: 1px solid #e2d9ca;
  border-radius: 7px;
  background: #fbf7ef;
  color: #8a7f70;
  font-size: 9.5px;
  font-weight: 650;
  white-space: nowrap;
}
.progress-track {
  height: 4px;
  margin: 20px 0 26px;
  overflow: hidden;
  border-radius: 8px;
  background: #efe7da;
}
.progress-track span {
  display: block;
  height: 100%;
  border-radius: 8px;
  background: var(--orange);
  transition: width 0.3s ease;
}
form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
label {
  display: flex;
  flex-direction: column;
  gap: 7px;
}
label > span {
  color: #6d675d;
  font-size: 10px;
  font-weight: 650;
  letter-spacing: 0.3px;
}
label > span b {
  color: #c25f2c;
}
.field-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
input,
select,
textarea {
  width: 100%;
  padding: 12px 13px;
  border: 1px solid #e2d9ca;
  border-radius: 8px;
  background: #fcfaf5;
  color: var(--charcoal);
  font-family: inherit;
  font-size: 13px;
  outline: none;
  transition: 0.2s;
}
textarea {
  resize: vertical;
  min-height: 76px;
}
select {
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23a69d90' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  background-size: 14px;
  padding-right: 36px;
  cursor: pointer;
}
select optgroup {
  color: #6d675d;
  font-weight: 650;
}
select option {
  color: var(--charcoal);
  font-weight: 400;
}
input:focus,
select:focus,
textarea:focus {
  border-color: #e7a17a;
  box-shadow: 0 0 0 3px rgba(233, 120, 54, 0.12);
}
input::placeholder,
textarea::placeholder {
  color: #b3aa9c;
}
.input-with-icon {
  position: relative;
}
.input-with-icon > svg {
  position: absolute;
  top: 50%;
  left: 13px;
  color: #a69d90;
  transform: translateY(-50%);
  pointer-events: none;
}
.input-with-icon input {
  padding-left: 38px;
}
.input-with-icon select {
  padding-left: 38px;
}
.field-error {
  color: #a5453a;
  font-size: 10px;
}
.field-hint {
  color: #999287;
  font-size: 9.5px;
}
.terms-row {
  flex-direction: row;
  align-items: flex-start;
  gap: 10px;
  padding: 13px;
  border: 1px solid #e6ded1;
  border-radius: 9px;
  background: #fbf8f2;
}
.terms-row input {
  width: 15px;
  height: 15px;
  margin-top: 1px;
  flex: 0 0 auto;
  accent-color: var(--orange);
}
.terms-row span {
  color: #6d675d;
  font-size: 10.5px;
  font-weight: 500;
  line-height: 1.6;
}
.auth-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #ebc7c0;
  border-radius: 8px;
  background: #fbeeeb;
  color: #a5453a;
  font-size: 11px;
  line-height: 1.5;
}
.form-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-top: 6px;
}
.action-note {
  color: #999287;
  font-size: 10px;
}
.primary-button,
.ghost-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 20px;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 700;
  transition: 0.2s;
}
.primary-button {
  border: 0;
  background: var(--orange);
  color: #fff;
}
.primary-button:hover:not(:disabled) {
  background: #d96527;
  transform: translateY(-1px);
}
.primary-button:disabled {
  opacity: 0.65;
  cursor: wait;
}
.ghost-button {
  border: 1px solid #e2d9ca;
  background: #fbf7ef;
  color: #6d675d;
}
.ghost-button:hover:not(:disabled) {
  border-color: #d7c6b2;
  color: var(--charcoal);
}
.summary-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 12px 14px;
  border: 1px solid #e6ded1;
  border-radius: 9px;
  background: #fbf8f2;
}
.summary-strip div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.summary-strip small {
  color: #a89e90;
  font-size: 8.5px;
  font-weight: 700;
  letter-spacing: 1px;
}
.summary-strip strong {
  font-size: 12.5px;
}
.summary-strip button {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: 0;
  background: transparent;
  color: #b85e2c;
  font-size: 10.5px;
  font-weight: 700;
}
.card-foot {
  margin: 22px 0 0;
  padding-top: 18px;
  border-top: 1px solid #efe7da;
  color: var(--muted);
  font-size: 10.5px;
  text-align: center;
}
.card-foot a {
  color: #b85e2c;
  font-weight: 700;
}
.spin {
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
@media (max-width: 960px) {
  .onboarding-main {
    grid-template-columns: 1fr;
    max-width: 680px;
    padding-top: 45px;
  }
  .onboarding-intro {
    padding-top: 0;
  }
  .onboarding-intro h1 {
    max-width: 620px;
  }
  .intro-steps {
    flex-direction: row;
  }
  .intro-step {
    flex: 1;
  }
}
@media (max-width: 600px) {
  .onboarding-nav {
    min-height: 68px;
  }
  .nav-links span {
    display: none;
  }
  .onboarding-main {
    padding-bottom: 45px;
  }
  .intro-steps {
    flex-direction: column;
  }
  .field-grid {
    grid-template-columns: 1fr;
  }
  .form-actions {
    flex-direction: column-reverse;
    align-items: stretch;
  }
  .action-note {
    text-align: center;
  }
  .step-chip {
    display: none;
  }
}
</style>
