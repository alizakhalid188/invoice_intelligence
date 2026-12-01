
<script setup lang="ts">
defineProps<{
  title: string
  description: string
}>()
</script>

<template>
  <section class="coming-page">
    <span class="eyebrow">INVOICE INTELLIGENCE / WORKSPACE</span>
    <h1>{{ title }}</h1>
    <p>{{ description }}</p>
    <div class="coming-card">
      <span class="coming-icon">✳</span>
      <div>
        <strong>{{ title }} workspace</strong>
        <p>This section is being prepared for your invoice auditing workflow.</p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.coming-page { padding: 12px 0; }
.eyebrow { color: var(--accent-strong); font-size: 12px; font-weight: 750; letter-spacing: 1.6px; }
h1 { margin: 12px 0 9px; font-size: 36px; letter-spacing: -1.3px; }
.coming-page > p { color: var(--text-muted); font-size: 15px; line-height: 1.6; }
.coming-card { display: flex; align-items: center; gap: 17px; margin-top: 30px; padding: 26px; border: 1px solid var(--border); border-radius: 14px; background: var(--surface); }
.coming-icon { display: grid; place-items: center; width: 48px; height: 48px; border-radius: 12px; background: var(--accent-soft); color: var(--accent); font-size: 24px; }
.coming-card strong { font-size: 15px; }
.coming-card p { margin: 5px 0 0; color: var(--text-muted); font-size: 13.5px; line-height: 1.5; }
</style>

