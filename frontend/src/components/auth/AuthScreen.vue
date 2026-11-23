<script setup lang="ts">
import { ref } from 'vue'

import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()

const email = ref('')
const password = ref('')

async function submit(): Promise<void> {
  if (auth.loading) return

  const success = await auth.login(email.value.trim(), password.value)

  if (success) {
    password.value = ''
  }
}
</script>

<template>
  <div class="auth-page">
    <RouterLink to="/" class="auth-brand">
      <span class="brand-mark">I</span>
      <span>Invoice<span class="brand-light"> Intelligence</span></span>
    </RouterLink>

    <div class="auth-card">
      <span class="auth-kicker">COMPANY WORKSPACE</span>
      <h1>Company sign in</h1>
      <p class="auth-sub">
        Sign in to review your company's invoices, vendors and risk scores.
      </p>

      <form @submit.prevent="submit">
        <label>
          <span>Company email</span>
          <input
            v-model="email"
            type="email"
            autocomplete="email"
            placeholder="finance@company.com"
            required
          />
        </label>

        <label>
          <span>Password</span>
          <input
            v-model="password"
            type="password"
            autocomplete="current-password"
            placeholder="Your password"
            required
          />
        </label>

        <p v-if="auth.error" class="auth-error">{{ auth.error }}</p>

        <button class="auth-submit" type="submit" :disabled="auth.loading">
          {{ auth.loading ? 'Please wait…' : 'Sign in' }}
        </button>
      </form>

      <div class="auth-divider"><span>New to the platform?</span></div>

      <RouterLink to="/onboarding" class="auth-onboard">
        Onboard your company
      </RouterLink>

      <p class="auth-foot">
        One account per company. Your invoices and vendors stay isolated from
        every other organisation on the platform.
      </p>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 26px;
  min-height: 100vh;
  padding: 40px 18px;
  background:
    radial-gradient(circle at 18% 12%, #f7e9dd 0, transparent 45%),
    radial-gradient(circle at 82% 88%, #e9eddf 0, transparent 45%),
    var(--cream);
}
.auth-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  font-weight: 750;
  letter-spacing: -0.6px;
}
.brand-mark {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 9px;
  background: var(--charcoal);
  color: var(--orange);
  font-size: 21px;
}
.brand-light {
  font-weight: 400;
}
.auth-card {
  width: min(432px, 100%);
  padding: 30px;
  border: 1px solid #e5ddcf;
  border-radius: 16px;
  background: var(--off-white);
  box-shadow: 0 24px 60px rgba(25, 25, 22, 0.08);
}
.auth-kicker {
  color: #a45c32;
  font-size: 9px;
  font-weight: 750;
  letter-spacing: 1.6px;
}
.auth-card h1 {
  margin: 14px 0 6px;
  font-size: 25px;
  letter-spacing: -1px;
}
.auth-sub {
  margin: 0 0 22px;
  color: var(--muted);
  font-size: 12px;
  line-height: 1.7;
}
form {
  display: flex;
  flex-direction: column;
  gap: 15px;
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
input {
  width: 100%;
  padding: 12px 13px;
  border: 1px solid #e2d9ca;
  border-radius: 8px;
  background: #fcfaf5;
  color: var(--charcoal);
  font-size: 13px;
  outline: none;
  transition: 0.2s;
}
input:focus {
  border-color: #e7a17a;
  box-shadow: 0 0 0 3px rgba(233, 120, 54, 0.12);
}
.auth-error {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #ebc7c0;
  border-radius: 8px;
  background: #fbeeeb;
  color: #a5453a;
  font-size: 11px;
  line-height: 1.5;
}
.auth-submit {
  margin-top: 4px;
  padding: 13px;
  border: 0;
  border-radius: 8px;
  background: var(--orange);
  color: white;
  font-size: 12px;
  font-weight: 700;
  transition: 0.2s;
}
.auth-submit:hover:not(:disabled) {
  background: #d96527;
  transform: translateY(-1px);
}
.auth-submit:disabled {
  opacity: 0.65;
  cursor: wait;
}
.auth-divider {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 22px 0 14px;
  color: #999287;
  font-size: 9px;
  letter-spacing: 0.4px;
  text-transform: uppercase;
}
.auth-divider::before,
.auth-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #e5ddcf;
}
.auth-onboard {
  display: block;
  padding: 12px;
  border: 1px solid #d8c9b7;
  border-radius: 8px;
  background: #fbf6ee;
  color: var(--charcoal);
  font-size: 12px;
  font-weight: 700;
  text-align: center;
  transition: 0.2s;
}
.auth-onboard:hover {
  border-color: #e7a17a;
  color: #b85e2c;
}
.auth-foot {
  margin: 18px 0 0;
  color: var(--muted);
  font-size: 10px;
  line-height: 1.6;
  text-align: center;
}
</style>
