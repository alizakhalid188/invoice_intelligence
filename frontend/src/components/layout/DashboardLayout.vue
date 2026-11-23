<script setup lang="ts">
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'

import AppSidebar from './AppSidebar.vue'
import AppHeader from './AppHeader.vue'
import AuthScreen from '../auth/AuthScreen.vue'
import { useAuthStore } from '../../stores/auth'

const auth = useAuthStore()
const { isAuthenticated } = storeToRefs(auth)

onMounted(() => {
  // Validate a cached token so an expired session drops back to sign-in.
  if (auth.token) {
    auth.fetchCurrentCompany()
  }
})
</script>

<template>
  <AuthScreen v-if="!isAuthenticated" />

  <div v-else class="dashboard-shell">
    <AppSidebar />
    <div class="dashboard-main">
      <AppHeader />
      <main class="dashboard-content">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.dashboard-shell { min-height: 100vh; background: var(--cream); }
.dashboard-main { min-height: 100vh; margin-left: 258px; }
.dashboard-content { max-width: 1600px; margin: 0 auto; padding: 32px 34px 55px; }
@media (max-width: 760px) {
  .dashboard-main { margin-left: 0; }
  .dashboard-content { padding: 22px 16px 40px; }
}
</style>
