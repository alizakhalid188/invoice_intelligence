<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type { Directive } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  Brain,
  ChartNoAxesCombined,
  CheckCircle2,
  CircleCheck,
  FileCheck2,
  FileSearch,
  GitCompareArrows,
  Landmark,
  ListChecks,
  Menu,
  Moon,
  Quote,
  Radar,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Star,
  Sun,
  Timer,
  Upload,
  Workflow,
  X,
} from 'lucide-vue-next'

import { useThemeStore } from '../stores/theme'

const router = useRouter()
const theme = useThemeStore()

/* ------------------------------------------------------------------ */
/* Scroll state                                                        */
/* ------------------------------------------------------------------ */
const scrolled = ref(false)
const progress = ref(0)
const menuOpen = ref(false)

function handleScroll(): void {
  scrolled.value = window.scrollY > 14

  const max = document.documentElement.scrollHeight - window.innerHeight
  progress.value = max > 0 ? Math.min(1, window.scrollY / max) : 0
}

/* ------------------------------------------------------------------ */
/* Scroll reveal directive                                             */
/* ------------------------------------------------------------------ */
const observers: IntersectionObserver[] = []

const vReveal: Directive<HTMLElement, number | undefined> = {
  mounted(el, binding) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return
    }

    el.classList.add('reveal')

    if (typeof binding.value === 'number') {
      el.style.transitionDelay = `${binding.value}ms`
    }

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            el.classList.add('reveal-visible')
            observer.unobserve(el)
          }
        }
      },
      { threshold: 0.12, rootMargin: '0px 0px -6% 0px' },
    )

    observer.observe(el)
    observers.push(observer)
  },
}

/* ------------------------------------------------------------------ */
/* Animated numbers                                                    */
/* ------------------------------------------------------------------ */
function easeOutCubic(value: number): number {
  return 1 - Math.pow(1 - value, 3)
}

function animateValue(
  to: number,
  duration: number,
  update: (value: number) => void,
  delay = 0,
): void {
  window.setTimeout(() => {
    const start = performance.now()

    const frame = (now: number) => {
      const progressValue = Math.min(1, (now - start) / duration)
      update(to * easeOutCubic(progressValue))

      if (progressValue < 1) {
        requestAnimationFrame(frame)
      }
    }

    requestAnimationFrame(frame)
  }, delay)
}

const heroTotal = ref(0)
const heroTotalLabel = computed(() => Math.round(heroTotal.value).toLocaleString())

const metrics = [
  { to: 2480, decimals: 0, suffix: '', label: 'Invoices under management' },
  { to: 128, decimals: 0, suffix: '', label: 'Flagged for human review' },
  { to: 34, decimals: 0, suffix: '', label: 'Duplicate matches caught' },
  { to: 12, decimals: 0, suffix: '%', label: 'High-risk concentration' },
]

const metricValues = ref(metrics.map(() => 0))
const metricsEl = ref<HTMLElement | null>(null)
let metricsObserver: IntersectionObserver | null = null
let metricsStarted = false

function formatMetric(value: number, decimals: number): string {
  return value.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

function startMetrics(): void {
  if (metricsStarted) return
  metricsStarted = true

  metrics.forEach((metric, index) => {
    animateValue(
      metric.to,
      1400,
      (value) => {
        metricValues.value[index] = value
      },
      index * 110,
    )
  })
}

/* ------------------------------------------------------------------ */
/* Content                                                             */
/* ------------------------------------------------------------------ */
const tickerItems = [
  'Duplicate detection',
  'AI risk scoring',
  'Vendor intelligence',
  'Audit-ready trails',
  'Real-time flags',
  'Human-in-the-loop review',
  'CSV · Excel · PDF',
]

const capabilities = [
  {
    icon: ScanSearch,
    tag: 'Capture',
    title: 'Intelligent invoice capture',
    text: 'Parse CSV, Excel and PDF records into one clean, searchable ledger for your finance team.',
    metric: '3 formats',
  },
  {
    icon: GitCompareArrows,
    tag: 'Duplicate guard',
    title: 'Duplicate detection',
    text: 'Cross-match invoice numbers, amounts and vendors so repeated payments never slip through.',
    metric: '34 caught',
  },
  {
    icon: Brain,
    tag: 'Machine learning',
    title: 'AI risk scoring',
    text: 'Score every invoice from 0–100 and put the records that need a human first in line.',
    metric: '0–100 score',
  },
  {
    icon: ShieldCheck,
    tag: 'Control',
    title: 'Audit-ready insights',
    text: 'Every review is timestamped and traceable, so your next audit starts with evidence.',
    metric: 'Full trail',
  },
  {
    icon: Workflow,
    tag: 'Workflow',
    title: 'Review queues',
    text: 'Route flagged invoices to the right reviewer with context and a clear next action.',
    metric: 'One queue',
  },
  {
    icon: ChartNoAxesCombined,
    tag: 'Insight',
    title: 'Vendor intelligence',
    text: 'Spot unusual spend patterns and emerging anomalies across every supplier relationship.',
    metric: 'Live trends',
  },
]

const signals = [
  { icon: FileCheck2, label: 'Invoice matched', value: 'INV-2048', tone: 'green' },
  { icon: ShieldAlert, label: 'Risk score', value: '82 · review', tone: 'red' },
  { icon: GitCompareArrows, label: 'Duplicate detected', value: '2 matches', tone: 'amber' },
  { icon: BadgeCheck, label: 'Approved by audit', value: 'Just now', tone: 'green' },
  { icon: Timer, label: 'Processed in', value: '3.4s', tone: 'neutral' },
  { icon: Landmark, label: 'Vendor verified', value: 'Northwind Ltd', tone: 'blue' },
  { icon: Radar, label: 'Anomaly signal', value: 'Amount +38%', tone: 'amber' },
]

const steps = [
  {
    icon: Upload,
    title: 'Upload invoices',
    text: 'Bring records in from CSV, Excel or PDF exports, in the format your team already uses.',
    tag: 'Minutes, not days',
  },
  {
    icon: Brain,
    title: 'Analyze with AI',
    text: 'Every record is normalized, cross-matched and scored for payment risk automatically.',
    tag: 'Automated pipeline',
  },
  {
    icon: ListChecks,
    title: 'Review what matters',
    text: 'Your auditors see a prioritized queue of flags with context and a clear decision trail.',
    tag: 'Human-led decisions',
  },
]

const queueRows = [
  { id: 'INV-2048', vendor: 'Northwind Trading', amount: '$12,480.00', risk: 82, status: 'Review' },
  { id: 'INV-2041', vendor: 'Atlas Components', amount: '$3,120.50', risk: 64, status: 'Review' },
  { id: 'INV-2033', vendor: 'Northwind Trading', amount: '$12,480.00', risk: 91, status: 'Duplicate' },
  { id: 'INV-2027', vendor: 'Meridian Supply', amount: '$8,940.00', risk: 18, status: 'Clear' },
]

function statusClass(status: string): string {
  return `status-${status.toLowerCase()}`
}

/* ------------------------------------------------------------------ */
/* Lifecycle                                                           */
/* ------------------------------------------------------------------ */
onMounted(() => {
  handleScroll()
  window.addEventListener('scroll', handleScroll, { passive: true })

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    heroTotal.value = 2480
    metricValues.value = metrics.map((metric) => metric.to)
    metricsStarted = true
    return
  }

  animateValue(2480, 1600, (value) => {
    heroTotal.value = value
  }, 450)

  if (metricsEl.value) {
    metricsObserver = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          startMetrics()
          metricsObserver?.disconnect()
        }
      },
      { threshold: 0.3 },
    )

    metricsObserver.observe(metricsEl.value)
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', handleScroll)
  metricsObserver?.disconnect()
  observers.forEach((observer) => observer.disconnect())
})
</script>

<template>
  <div class="landing">
    <div class="scroll-progress" :style="{ transform: `scaleX(${progress})` }"></div>

    <header class="site-nav" :class="{ 'is-scrolled': scrolled }">
      <div class="page-container nav-inner">
        <RouterLink to="/" class="brand" @click="menuOpen = false">
          <span class="brand-mark">I</span>
          <span>Invoice<span class="brand-light"> Intelligence</span></span>
        </RouterLink>

        <nav class="desktop-nav" aria-label="Primary">
          <a href="#features">Platform</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">Why it matters</a>
        </nav>

        <div class="nav-actions">
          <button
            type="button"
            class="nav-theme"
            role="switch"
            aria-label="Dark theme"
            :aria-checked="theme.isDark"
            :title="theme.isDark ? 'Switch to light theme' : 'Switch to dark theme'"
            @click="theme.toggle()"
          >
            <Sun v-if="theme.isDark" :size="17" />
            <Moon v-else :size="17" />
          </button>
          <button type="button" class="nav-login" @click="router.push('/dashboard')">Sign in</button>
          <button
            type="button"
            class="orange-button nav-cta cta-primary"
            @click="router.push('/onboarding')"
          >
            Get started <ArrowRight :size="15" />
          </button>
          <button
            type="button"
            class="menu-toggle"
            :aria-expanded="menuOpen"
            aria-label="Toggle navigation"
            @click="menuOpen = !menuOpen"
          >
            <X v-if="menuOpen" :size="19" />
            <Menu v-else :size="19" />
          </button>
        </div>
      </div>

      <Transition name="menu">
        <nav v-if="menuOpen" class="mobile-menu" aria-label="Mobile">
          <a href="#features" @click="menuOpen = false">Platform</a>
          <a href="#how-it-works" @click="menuOpen = false">How it works</a>
          <a href="#about" @click="menuOpen = false">Why it matters</a>
          <button type="button" class="nav-login" @click="router.push('/dashboard')">Sign in</button>
          <button
            type="button"
            class="orange-button"
            @click="router.push('/onboarding')"
          >
            Get started <ArrowRight :size="15" />
          </button>
        </nav>
      </Transition>
    </header>

    <main>
      <!-- Hero -->
      <section class="hero">
        <div class="hero-halo halo-a"></div>
        <div class="hero-halo halo-b"></div>

        <div class="page-container hero-grid">
          <div class="hero-copy">
            <span class="eyebrow">
              <span class="pulse-dot"></span>
              INTELLIGENT FINANCIAL CONTROL
            </span>

            <h1>
              Every invoice tells a story.
              <span class="accent-line">Catch the suspicious ones.</span>
            </h1>

            <p class="hero-description">
              Bring clarity to invoice auditing. Identify duplicate records, surface unusual
              patterns and put the right invoices in front of your team before payments go out.
            </p>

            <div class="hero-actions">
              <button
                type="button"
                class="orange-button cta-primary hero-cta"
                @click="router.push('/onboarding')"
              >
                Onboard your company <ArrowRight :size="17" />
              </button>
              <a href="#how-it-works" class="outline-button">
                See how it works <ChevronRight :size="15" />
              </a>
            </div>

            <div class="hero-trust">
              <div class="trust-avatars" aria-hidden="true">
                <span>AM</span>
                <span>JR</span>
                <span>SK</span>
                <span class="trust-check"><CheckCircle2 :size="14" /></span>
              </div>
              <p>Built for finance teams that review, not guess.</p>
            </div>
          </div>

          <div class="hero-visual">
            <div class="preview-shell">
              <div class="preview-topbar">
                <div class="preview-dots" aria-hidden="true"><i></i><i></i><i></i></div>
                <span class="preview-url">invoice-intelligence.app / overview</span>
                <span class="preview-live"><i></i> LIVE</span>
              </div>

              <div class="preview-body">
                <div class="preview-heading">
                  <div>
                    <span class="preview-label">TOTAL INVOICES</span>
                    <strong class="preview-total">{{ heroTotalLabel }}</strong>
                  </div>
                  <span class="preview-period">This quarter</span>
                </div>

                <div class="preview-chart">
                  <svg
                    viewBox="0 0 320 84"
                    preserveAspectRatio="none"
                    role="img"
                    aria-label="Invoice risk trend preview"
                  >
                    <defs>
                      <linearGradient id="sparkFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#E97836" stop-opacity="0.38" />
                        <stop offset="100%" stop-color="#E97836" stop-opacity="0" />
                      </linearGradient>
                    </defs>
                    <path
                      class="spark-area"
                      d="M0,66 C22,62 34,54 52,55 C74,56 86,40 108,43 C132,46 142,30 166,33 C192,36 202,50 226,42 C250,34 268,18 296,14 L320,12 L320,84 L0,84 Z"
                      fill="url(#sparkFill)"
                    />
                    <path
                      class="spark-line"
                      d="M0,66 C22,62 34,54 52,55 C74,56 86,40 108,43 C132,46 142,30 166,33 C192,36 202,50 226,42 C250,34 268,18 296,14 L320,12"
                      fill="none"
                      stroke="#F39A63"
                      stroke-width="2.5"
                      stroke-linecap="round"
                    />
                    <circle class="spark-dot" cx="313" cy="13" r="3.5" fill="#F39A63" />
                  </svg>
                  <div class="chart-legend">
                    <span>Jan</span><span>Feb</span><span>Mar</span><span>Apr</span><span>May</span>
                  </div>
                </div>

                <div class="preview-stats">
                  <div class="preview-stat">
                    <span>Flagged records</span>
                    <strong>128</strong>
                    <small>Requires review</small>
                  </div>
                  <div class="preview-stat">
                    <span>Duplicate records</span>
                    <strong>34</strong>
                    <small>Potential matches</small>
                  </div>
                </div>

                <div class="risk-panel">
                  <div class="risk-panel-heading">
                    <strong>Risk distribution</strong>
                    <span>Preview</span>
                  </div>
                  <div class="risk-bar" aria-hidden="true">
                    <span class="risk-low"></span>
                    <span class="risk-medium"></span>
                    <span class="risk-high"></span>
                  </div>
                  <div class="risk-legend">
                    <span>Low <b>65%</b></span>
                    <span>Medium <b>23%</b></span>
                    <span>High <b>12%</b></span>
                  </div>
                </div>

                <div class="preview-alert">
                  <span class="alert-symbol"><ShieldCheck :size="17" /></span>
                  <div>
                    <strong>Risk analysis ready</strong>
                    <p>Flagged invoices are queued for human review.</p>
                  </div>
                  <ArrowRight :size="16" />
                </div>
              </div>
            </div>

            <div class="float-chip chip-a">
              <span class="chip-icon"><GitCompareArrows :size="15" /></span>
              <div><strong>Duplicate blocked</strong><small>INV-2033 · $12,480</small></div>
            </div>

            <div class="float-chip chip-b">
              <span class="chip-icon chip-icon--risk"><ShieldAlert :size="15" /></span>
              <div><strong>Risk score 82</strong><small>Review recommended</small></div>
            </div>
          </div>
        </div>

        <div class="ticker" aria-label="Platform capabilities">
          <div class="ticker-track">
            <div v-for="copy in 2" :key="copy" class="ticker-group" :aria-hidden="copy === 2">
              <span v-for="item in tickerItems" :key="item" class="ticker-item">
                {{ item }} <Sparkles :size="12" />
              </span>
            </div>
          </div>
        </div>
      </section>

      <!-- Auto-moving capability cards -->
      <section id="features" class="capabilities">
        <div class="page-container section-head">
          <div v-reveal>
            <span class="kicker">THE PLATFORM</span>
            <h2>Financial clarity, <em>in motion.</em></h2>
          </div>
          <p v-reveal="90" class="section-copy">
            A connected set of tools that moves your team from manual checking to confident,
            evidence-backed invoice review.
          </p>
        </div>

        <div class="marquee" v-reveal="60">
          <div class="marquee-track track-left">
            <div v-for="copy in 2" :key="copy" class="marquee-group" :aria-hidden="copy === 2">
              <article v-for="card in capabilities" :key="`${copy}-${card.title}`" class="cap-card">
                <div class="cap-top">
                  <span class="cap-icon"><component :is="card.icon" :size="20" /></span>
                  <span class="cap-tag">{{ card.tag }}</span>
                </div>
                <h3>{{ card.title }}</h3>
                <p>{{ card.text }}</p>
                <div class="cap-foot">
                  <span>{{ card.metric }}</span>
                  <ArrowUpRight :size="16" />
                </div>
              </article>
            </div>
          </div>
        </div>

        <div class="marquee marquee-second" v-reveal="120">
          <div class="marquee-track track-right">
            <div v-for="copy in 2" :key="copy" class="marquee-group" :aria-hidden="copy === 2">
              <article
                v-for="signal in signals"
                :key="`${copy}-${signal.label}`"
                class="signal-card"
              >
                <span class="signal-icon" :class="`tone-${signal.tone}`">
                  <component :is="signal.icon" :size="16" />
                </span>
                <div>
                  <span class="signal-label">{{ signal.label }}</span>
                  <strong class="signal-value">{{ signal.value }}</strong>
                </div>
              </article>
            </div>
          </div>
        </div>
      </section>

      <!-- Platform split -->
      <section class="platform page-container">
        <div class="platform-copy" v-reveal>
          <span class="kicker">BUILT FOR THE AUDIT DESK</span>
          <h2>From a thousand rows to <em>the one that matters.</em></h2>
          <p class="platform-description">
            Invoice Intelligence does the first pass for you, then hands your auditors a short,
            prioritized list with the reasoning already attached.
          </p>

          <ul class="check-list">
            <li>
              <CircleCheck :size="17" />
              <span><strong>See the signal, not the noise.</strong> Flags are ranked by risk, value and history.</span>
            </li>
            <li>
              <CircleCheck :size="17" />
              <span><strong>Keep humans in control.</strong> Every approval, rejection and note is recorded.</span>
            </li>
            <li>
              <CircleCheck :size="17" />
              <span><strong>Move at your pace.</strong> Start with one team, then extend across the finance function.</span>
            </li>
          </ul>

          <button
            type="button"
            class="outline-button platform-button"
            @click="router.push('/dashboard')"
          >
            Explore the workspace <ArrowRight :size="16" />
          </button>
        </div>

        <div class="queue-panel" v-reveal="130">
          <div class="queue-head">
            <div>
              <span class="queue-kicker">REVIEW QUEUE</span>
              <strong>Needs attention</strong>
            </div>
            <span class="queue-count">4 open</span>
          </div>

          <div class="queue-list">
            <div v-for="row in queueRows" :key="row.id" class="queue-row">
              <span class="queue-avatar"><FileSearch :size="16" /></span>
              <div class="queue-main">
                <strong>{{ row.id }}</strong>
                <span>{{ row.vendor }}</span>
              </div>
              <span class="queue-amount">{{ row.amount }}</span>
              <span class="queue-risk" :class="{ risky: row.risk >= 75 }">{{ row.risk }}</span>
              <span class="queue-status" :class="statusClass(row.status)">{{ row.status }}</span>
            </div>
          </div>

          <div class="queue-foot">
            <span><ShieldCheck :size="14" /> Every decision logged for audit</span>
            <ArrowRight :size="15" />
          </div>
        </div>
      </section>

      <!-- How it works -->
      <section id="how-it-works" class="process">
        <div class="page-container">
          <div class="section-head">
            <div v-reveal>
              <span class="kicker">A SIMPLE WORKFLOW</span>
              <h2>From raw records to <em>clear decisions.</em></h2>
            </div>
            <p v-reveal="90" class="section-copy">
              Three steps that fit around your existing review process, without adding
              another spreadsheet to maintain.
            </p>
          </div>

          <div class="steps" v-reveal="60">
            <span class="step-line" aria-hidden="true"><i></i></span>

            <article v-for="(step, index) in steps" :key="step.title" class="step-card">
              <span class="step-number">0{{ index + 1 }}</span>
              <span class="step-icon"><component :is="step.icon" :size="20" /></span>
              <h3>{{ step.title }}</h3>
              <p>{{ step.text }}</p>
              <span class="step-tag">{{ step.tag }}</span>
            </article>
          </div>
        </div>
      </section>

      <!-- Metrics -->
      <section class="metrics page-container">
        <div ref="metricsEl" class="metrics-panel" v-reveal>
          <div class="metrics-glow"></div>
          <div class="metrics-head">
            <span class="kicker kicker-light">A LIVE LOOK AT THE DESK</span>
            <span class="metrics-note">Illustrative preview data</span>
          </div>

          <div class="metrics-grid">
            <div v-for="(metric, index) in metrics" :key="metric.label" class="metric">
              <strong>{{ formatMetric(metricValues[index], metric.decimals) }}{{ metric.suffix }}</strong>
              <span>{{ metric.label }}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- Quote -->
      <section class="testimonial page-container">
        <div class="quote-card" v-reveal>
          <Quote class="quote-mark" :size="34" />
          <div class="quote-stars" aria-label="Five out of five">
            <Star v-for="star in 5" :key="star" :size="14" />
          </div>
          <blockquote>
            “We stopped chasing duplicates across spreadsheets. The queue tells us where to look,
            and the audit trail tells us why — that changed the tone of our review meetings.”
          </blockquote>
          <div class="quote-author">
            <span class="quote-avatar">AM</span>
            <div>
              <strong>Amara Mensah</strong>
              <span>Finance Operations Lead</span>
            </div>
          </div>
        </div>
      </section>

      <!-- CTA -->
      <section id="about" class="cta page-container">
        <div class="cta-panel" v-reveal>
          <div class="cta-glow"></div>
          <div class="cta-copy">
            <span class="kicker kicker-light">TAKE CONTROL</span>
            <h2>Make every invoice <em>count.</em></h2>
            <p>Set up your company and review your first risk-scored invoice in minutes.</p>
          </div>
          <div class="cta-actions">
            <button
              type="button"
              class="orange-button cta-primary"
              @click="router.push('/onboarding')"
            >
              Onboard your company <ArrowRight :size="17" />
            </button>
            <button
              type="button"
              class="cta-ghost"
              @click="router.push('/dashboard')"
            >
              View the dashboard
            </button>
          </div>
        </div>
      </section>
    </main>

    <footer class="landing-footer">
      <div class="page-container footer-inner">
        <div class="footer-brand">
          <RouterLink to="/" class="brand">
            <span class="brand-mark">I</span>
            <span>Invoice<span class="brand-light"> Intelligence</span></span>
          </RouterLink>
          <p>Intelligent invoice auditing and financial insights.</p>
        </div>

        <nav class="footer-links" aria-label="Footer">
          <a href="#features">Platform</a>
          <a href="#how-it-works">Workflow</a>
          <a href="#about">Why it matters</a>
          <button type="button" @click="router.push('/dashboard')">Dashboard</button>
        </nav>

        <span class="footer-copy">© 2026 Invoice Intelligence</span>
      </div>
    </footer>
  </div>
</template>

<style scoped>
/* ------------------------------------------------------------------ */
/* Base                                                                */
/* ------------------------------------------------------------------ */
:global(html) {
  scroll-behavior: smooth;
  scroll-padding-top: 96px;
}

.landing {
  position: relative;
  background: var(--bg);
  color: var(--text-strong);
}

.scroll-progress {
  position: fixed;
  inset: 0 0 auto;
  height: 2px;
  z-index: 80;
  transform-origin: 0 50%;
  background: linear-gradient(90deg, var(--accent), var(--accent-border));
  transition: transform 0.08s linear;
  pointer-events: none;
}

/* ------------------------------------------------------------------ */
/* Navigation                                                          */
/* ------------------------------------------------------------------ */
.site-nav {
  position: sticky;
  top: 0;
  z-index: 60;
  border-bottom: 1px solid transparent;
  background: rgb(var(--bg-rgb) / 0.72);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  animation: nav-in 0.7s cubic-bezier(0.22, 1, 0.36, 1) both;
  transition: background 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
}

.site-nav.is-scrolled {
  background: rgb(var(--surface-rgb) / 0.9);
  border-bottom-color: var(--border);
  box-shadow: 0 10px 34px -22px var(--landing-shadow);
}

.nav-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 78px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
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
  background: var(--contrast-surface);
  color: var(--accent);
  font-size: 21px;
  transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1);
}

.brand:hover .brand-mark {
  transform: rotate(-6deg) scale(1.04);
}

.brand-light {
  font-weight: 400;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 32px;
  font-size: 13px;
  color: var(--text-muted);
}

.desktop-nav a {
  position: relative;
  padding-block: 6px;
  transition: color 0.2s ease;
}

.desktop-nav a::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 1.5px;
  background: var(--accent);
  transform: scaleX(0);
  transform-origin: 0 50%;
  transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}

.desktop-nav a:hover {
  color: var(--accent);
}

.desktop-nav a:hover::after {
  transform: scaleX(1);
}

.nav-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.nav-login {
  border: 0;
  background: transparent;
  color: var(--text-muted);
  font-size: 13px;
  font-weight: 600;
  transition: color 0.2s ease;
}

.nav-login:hover {
  color: var(--accent);
}

.nav-theme {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--border-strong);
  border-radius: 10px;
  background: rgb(var(--surface-rgb) / 0.6);
  color: var(--text-muted);
  transition: border-color 0.2s ease, background 0.2s ease, color 0.2s ease, transform 0.2s ease;
}

.nav-theme:hover {
  border-color: var(--accent-border);
  background: var(--surface);
  color: var(--accent-strong);
}

.nav-theme:active {
  transform: scale(0.94);
}

.nav-cta {
  padding: 10px 18px;
  font-size: 13px;
}

.menu-toggle {
  display: none;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--border-strong);
  border-radius: 10px;
  background: var(--surface);
  color: var(--text-strong);
}

.mobile-menu {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 24px 22px;
  border-bottom: 1px solid var(--border);
  background: rgb(var(--surface-rgb) / 0.98);
  box-shadow: 0 26px 40px -26px var(--landing-shadow);
}

.mobile-menu a,
.mobile-menu > .nav-login {
  padding: 12px 4px;
  border-bottom: 1px solid var(--border-soft);
  text-align: left;
  font-size: 14px;
  font-weight: 600;
}

.mobile-menu > .orange-button {
  margin-top: 12px;
}

.menu-enter-active,
.menu-leave-active {
  transition: opacity 0.24s ease, transform 0.24s ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}

/* ------------------------------------------------------------------ */
/* Buttons                                                             */
/* ------------------------------------------------------------------ */
.cta-primary {
  position: relative;
  overflow: hidden;
  box-shadow: 0 12px 26px -14px rgb(var(--accent-rgb) / 0.9);
}

.cta-primary::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(110deg, transparent 32%, rgba(255, 255, 255, 0.42) 50%, transparent 68%);
  transform: translateX(-130%);
  transition: transform 0.7s ease;
}

.cta-primary:hover::after {
  transform: translateX(130%);
}

.cta-primary svg {
  transition: transform 0.25s ease;
}

.cta-primary:hover svg {
  transform: translateX(3px);
}

.hero-cta {
  padding: 14px 22px;
  font-size: 14px;
}

.hero-actions .outline-button {
  gap: 6px;
  padding: 13px 18px;
  background: rgb(var(--surface-rgb) / 0.5);
}

.hero-actions .outline-button svg {
  transition: transform 0.25s ease;
}

.hero-actions .outline-button:hover svg {
  transform: translateX(3px);
}

.landing .outline-button {
  border-color: var(--border-strong);
  color: var(--text-strong);
}

.landing .outline-button:hover {
  border-color: var(--accent-border);
  background: rgb(var(--surface-rgb) / 0.75);
}

/* ------------------------------------------------------------------ */
/* Hero                                                                */
/* ------------------------------------------------------------------ */
.hero {
  position: relative;
  overflow: hidden;
  padding: 76px 0 0;
}

.hero-halo {
  position: absolute;
  border-radius: 50%;
  filter: blur(70px);
  pointer-events: none;
  animation: halo-drift 12s ease-in-out infinite alternate;
}

.halo-a {
  width: 420px;
  height: 420px;
  top: -140px;
  right: -80px;
  background: rgb(var(--accent-rgb) / 0.2);
}

.halo-b {
  width: 360px;
  height: 360px;
  top: 220px;
  left: -180px;
  background: rgb(var(--success-rgb) / 0.16);
  animation-delay: -5s;
}

.hero-grid {
  position: relative;
  display: grid;
  grid-template-columns: 1.04fr 0.96fr;
  align-items: center;
  gap: 60px;
  padding-bottom: 64px;
}

.hero-copy > * {
  animation: fade-up 0.85s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.hero-copy > :nth-child(1) { animation-delay: 0.05s; }
.hero-copy > :nth-child(2) { animation-delay: 0.13s; }
.hero-copy > :nth-child(3) { animation-delay: 0.24s; }
.hero-copy > :nth-child(4) { animation-delay: 0.34s; }
.hero-copy > :nth-child(5) { animation-delay: 0.44s; }

.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 8px 13px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: rgb(var(--surface-rgb) / 0.72);
  color: var(--accent-strong);
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 1.7px;
}

.pulse-dot {
  position: relative;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent);
}

.pulse-dot::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  background: var(--accent);
  animation: pulse-ring 2.2s ease-out infinite;
}

.hero-copy h1 {
  max-width: 620px;
  margin: 24px 0 22px;
  font-size: clamp(43px, 5.2vw, 74px);
  font-weight: 750;
  line-height: 1.03;
  letter-spacing: -3.4px;
}

.accent-line {
  display: block;
  color: var(--accent);
}

.hero-description {
  max-width: 510px;
  color: var(--text-muted);
  font-size: 15px;
  line-height: 1.85;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-top: 30px;
}

.hero-trust {
  display: flex;
  align-items: center;
  gap: 13px;
  margin-top: 36px;
}

.hero-trust p {
  color: var(--text-muted);
  font-size: 11.5px;
}

.trust-avatars {
  display: flex;
  align-items: center;
  padding-left: 7px;
}

.trust-avatars span {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  margin-left: -7px;
  border: 2px solid var(--bg);
  border-radius: 50%;
  background: var(--neutral-soft);
  color: var(--text-muted);
  font-size: 9px;
  font-weight: 700;
}

.trust-avatars span:nth-child(2) {
  background: var(--surface-hover);
}

.trust-avatars span:nth-child(3) {
  background: var(--accent-soft);
}

.trust-avatars .trust-check {
  background: var(--contrast-surface);
  color: var(--accent);
}

/* Hero product preview */
.hero-visual {
  position: relative;
  animation: visual-in 1s cubic-bezier(0.22, 1, 0.36, 1) 0.25s both;
}

.hero-visual::before {
  content: '';
  position: absolute;
  inset: -44px;
  z-index: -1;
  background: radial-gradient(circle at 62% 32%, rgb(var(--accent-rgb) / 0.3), transparent 62%);
  filter: blur(26px);
  animation: glow-breathe 9s ease-in-out infinite alternate;
}

.preview-shell {
  position: relative;
  padding: 13px;
  border-radius: 20px;
  background: linear-gradient(160deg, var(--preview-shell-start), var(--preview-shell-end));
  box-shadow:
    0 44px 90px -34px var(--landing-shadow-strong),
    inset 0 0 0 1px rgba(255, 255, 255, 0.06);
  transform: perspective(1600px) rotateY(-6deg) rotateX(2deg);
  transition: transform 0.7s cubic-bezier(0.22, 1, 0.36, 1);
}

.hero-visual:hover .preview-shell {
  transform: perspective(1600px) rotateY(-1.5deg) rotateX(0) translateY(-5px);
}

.preview-topbar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 4px 6px 13px;
}

.preview-dots {
  display: flex;
  gap: 4px;
}

.preview-dots i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--contrast-border);
}

.preview-dots i:first-child { background: var(--preview-dot-accent); }

.preview-url {
  flex: 1;
  color: var(--contrast-subtle);
  font-size: 8.5px;
  letter-spacing: 0.5px;
}

.preview-live {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--preview-live);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 1px;
}

.preview-live i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--success);
  animation: live-pulse 1.8s ease-in-out infinite;
}

.preview-body {
  padding: 20px;
  border-radius: 13px;
  background: var(--preview-body);
  color: var(--contrast-text);
}

.preview-heading {
  display: flex;
  align-items: end;
  justify-content: space-between;
}

.preview-label {
  color: var(--contrast-muted);
  font-size: 9px;
  letter-spacing: 1.1px;
}

.preview-total {
  display: block;
  margin-top: 6px;
  font-size: 36px;
  font-weight: 650;
  letter-spacing: -1.8px;
  font-variant-numeric: tabular-nums;
}

.preview-period {
  padding: 6px 9px;
  border: 1px solid var(--contrast-border);
  border-radius: 5px;
  color: var(--contrast-muted);
  font-size: 9px;
}

.preview-chart {
  margin: 16px 0 14px;
}

.preview-chart svg {
  display: block;
  width: 100%;
  height: 74px;
}

.spark-line {
  stroke-dasharray: 520;
  stroke-dashoffset: 520;
  animation: draw-line 2s cubic-bezier(0.22, 1, 0.36, 1) 0.7s forwards;
}

.spark-area {
  opacity: 0;
  animation: fade-in 1.4s ease 1.2s forwards;
}

.spark-dot {
  opacity: 0;
  animation: fade-in 0.5s ease 2.4s forwards, dot-pulse 2.4s ease-in-out 2.8s infinite;
}

.chart-legend {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
  color: var(--contrast-subtle);
  font-size: 8px;
}

.preview-stats {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.preview-stat {
  padding: 13px 14px;
  border: 1px solid var(--contrast-border);
  border-radius: 9px;
  background: var(--contrast-surface);
  transition: border-color 0.3s ease, transform 0.3s ease;
}

.preview-stat:hover {
  border-color: var(--preview-border-strong);
  transform: translateY(-2px);
}

.preview-stat span,
.preview-stat small {
  display: block;
  color: var(--contrast-muted);
  font-size: 9px;
}

.preview-stat strong {
  display: block;
  margin: 7px 0 3px;
  font-size: 22px;
  font-variant-numeric: tabular-nums;
}

.risk-panel {
  margin-top: 12px;
  padding: 14px;
  border: 1px solid var(--contrast-border);
  border-radius: 9px;
}

.risk-panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 10px;
}

.risk-panel-heading span {
  color: var(--contrast-subtle);
  font-size: 8px;
}

.risk-bar {
  display: flex;
  gap: 3px;
  height: 7px;
  margin: 13px 0 9px;
  overflow: hidden;
  border-radius: 8px;
}

.risk-bar span {
  display: block;
  transform: scaleX(0);
  transform-origin: 0 50%;
  animation: grow-bar 1s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.risk-low { flex: 65; background: var(--success); animation-delay: 1.1s; }
.risk-medium { flex: 23; background: var(--warning); animation-delay: 1.25s; }
.risk-high { flex: 12; background: var(--danger); animation-delay: 1.4s; }

.risk-legend {
  display: flex;
  justify-content: space-between;
  color: var(--contrast-muted);
  font-size: 8.5px;
}

.risk-legend b {
  margin-left: 3px;
  color: var(--contrast-text);
}

.preview-alert {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding: 11px 12px;
  border-radius: 8px;
  background: var(--preview-alert);
}

.alert-symbol {
  display: grid;
  place-items: center;
  width: 31px;
  height: 31px;
  flex: 0 0 auto;
  border-radius: 8px;
  background: var(--preview-accent-soft);
  color: var(--contrast-accent);
}

.preview-alert div {
  flex: 1;
}

.preview-alert strong {
  font-size: 10px;
}

.preview-alert p {
  margin: 2px 0 0;
  color: var(--contrast-muted);
  font-size: 8.5px;
}

.preview-alert > svg {
  color: var(--contrast-subtle);
}

.float-chip {
  position: absolute;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 10px 13px;
  border: 1px solid var(--border);
  border-radius: 12px;
  background: rgb(var(--surface-rgb) / 0.95);
  box-shadow: 0 20px 42px -18px var(--landing-shadow);
  backdrop-filter: blur(8px);
  animation: float-y 6.5s ease-in-out infinite;
}

.float-chip strong {
  display: block;
  font-size: 10.5px;
  line-height: 1.25;
}

.float-chip small {
  display: block;
  margin-top: 1px;
  color: var(--text-muted);
  font-size: 8.5px;
}

.chip-icon {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--accent-strong);
}

.chip-icon--risk {
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.chip-a {
  top: -24px;
  right: -16px;
}

.chip-b {
  bottom: -22px;
  left: -24px;
  animation-delay: -3s;
}

/* Ticker */
.ticker {
  position: relative;
  overflow: hidden;
  border-block: 1px solid var(--border);
  background: rgb(var(--surface-rgb) / 0.45);
  mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent);
}

.ticker-track {
  display: flex;
  width: max-content;
  animation: scroll-left 36s linear infinite;
}

.ticker:hover .ticker-track {
  animation-play-state: paused;
}

.ticker-group {
  display: flex;
  align-items: center;
  gap: 30px;
  padding: 15px 30px 15px 0;
}

.ticker-item {
  display: inline-flex;
  align-items: center;
  gap: 14px;
  color: var(--text-muted);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.4px;
  white-space: nowrap;
}

.ticker-item svg {
  color: var(--accent-soft-text);
}

/* ------------------------------------------------------------------ */
/* Section headings                                                    */
/* ------------------------------------------------------------------ */
.kicker {
  display: inline-block;
  color: var(--accent-strong);
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 1.8px;
}

.kicker-light {
  color: var(--contrast-accent);
}

.section-head {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: 40px;
  margin-bottom: 38px;
}

.section-head h2 {
  max-width: 620px;
  margin: 14px 0 0;
  font-size: clamp(30px, 3.8vw, 46px);
  font-weight: 750;
  line-height: 1.12;
  letter-spacing: -2px;
}

.section-head h2 em,
.platform-copy h2 em,
.cta-panel h2 em {
  color: var(--accent);
  font-style: normal;
}

.section-copy {
  max-width: 360px;
  padding-bottom: 5px;
  color: var(--text-muted);
  font-size: 13.5px;
  line-height: 1.8;
}

/* ------------------------------------------------------------------ */
/* Auto-moving cards                                                   */
/* ------------------------------------------------------------------ */
.capabilities {
  padding: 92px 0 84px;
}

.marquee {
  position: relative;
  overflow: hidden;
  mask-image: linear-gradient(90deg, transparent, #000 5%, #000 95%, transparent);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 5%, #000 95%, transparent);
}

.marquee-track {
  display: flex;
  width: max-content;
  animation: scroll-left 54s linear infinite;
}

.marquee-second {
  margin-top: 16px;
}

.track-right {
  animation: scroll-right 44s linear infinite;
}

.marquee:hover .marquee-track,
.marquee:focus-within .marquee-track {
  animation-play-state: paused;
}

.marquee-group {
  display: flex;
  gap: 16px;
  padding-right: 16px;
}

.cap-card {
  position: relative;
  width: 314px;
  flex: 0 0 auto;
  padding: 23px;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: linear-gradient(180deg, var(--surface), var(--surface-sunken));
  box-shadow: inset 0 1px 0 var(--landing-inset-highlight);
  transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.35s ease, border-color 0.35s ease;
}

.cap-card::before {
  content: '';
  position: absolute;
  inset: 0 0 auto;
  height: 2px;
  background: linear-gradient(90deg, var(--accent), var(--accent-border));
  transform: scaleX(0);
  transform-origin: 0 50%;
  transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.cap-card:hover {
  transform: translateY(-6px);
  border-color: var(--accent-border);
  box-shadow: 0 28px 46px -26px var(--landing-shadow);
}

.cap-card:hover::before {
  transform: scaleX(1);
}

.cap-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.cap-icon {
  display: grid;
  place-items: center;
  width: 42px;
  height: 42px;
  border-radius: 11px;
  background: var(--accent-soft);
  color: var(--accent-strong);
  transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1);
}

.cap-card:hover .cap-icon {
  transform: rotate(-6deg) scale(1.06);
}

.cap-tag {
  color: var(--text-subtle);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 1.1px;
  text-transform: uppercase;
}

.cap-card h3 {
  margin: 20px 0 9px;
  font-size: 15.5px;
  font-weight: 700;
  letter-spacing: -0.2px;
}

.cap-card p {
  color: var(--text-muted);
  font-size: 12px;
  line-height: 1.75;
}

.cap-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 19px;
  padding-top: 14px;
  border-top: 1px solid var(--border-soft);
  color: var(--accent-strong);
  font-size: 10.5px;
  font-weight: 700;
}

.cap-foot svg {
  transition: transform 0.3s ease;
}

.cap-card:hover .cap-foot svg {
  transform: translate(2px, -2px);
}

.signal-card {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 254px;
  flex: 0 0 auto;
  padding: 12px 15px;
  border: 1px solid var(--border);
  border-radius: 13px;
  background: rgb(var(--surface-rgb) / 0.8);
  transition: border-color 0.3s ease, transform 0.3s ease;
}

.signal-card:hover {
  border-color: var(--accent-border);
  transform: translateY(-3px);
}

.signal-icon {
  display: grid;
  place-items: center;
  width: 33px;
  height: 33px;
  flex: 0 0 auto;
  border-radius: 9px;
}

.tone-green { background: var(--success-soft); color: var(--success-strong); }
.tone-red { background: var(--danger-soft); color: var(--danger-strong); }
.tone-amber { background: var(--warning-soft); color: var(--warning-strong); }
.tone-blue { background: var(--info-soft); color: var(--info); }
.tone-neutral { background: var(--neutral-soft); color: var(--neutral-soft-text); }

.signal-label {
  display: block;
  color: var(--text-muted);
  font-size: 9.5px;
}

.signal-value {
  display: block;
  margin-top: 2px;
  font-size: 11.5px;
  font-weight: 700;
}

.marquee-hint {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 24px;
  color: var(--text-subtle);
  font-size: 10px;
  letter-spacing: 0.4px;
}

/* ------------------------------------------------------------------ */
/* Platform split                                                      */
/* ------------------------------------------------------------------ */
.platform {
  display: grid;
  grid-template-columns: 0.92fr 1.08fr;
  align-items: center;
  gap: 64px;
  padding-block: 88px;
}

.platform-copy h2 {
  margin: 14px 0 16px;
  font-size: clamp(30px, 3.8vw, 45px);
  font-weight: 750;
  line-height: 1.12;
  letter-spacing: -2px;
}

.platform-description {
  max-width: 460px;
  color: var(--text-muted);
  font-size: 14px;
  line-height: 1.85;
}

.check-list {
  display: grid;
  gap: 15px;
  margin: 26px 0 30px;
  padding: 0;
  list-style: none;
}

.check-list li {
  display: flex;
  gap: 11px;
  color: var(--text-muted);
  font-size: 12.5px;
  line-height: 1.7;
}

.check-list svg {
  flex: 0 0 auto;
  margin-top: 2px;
  color: var(--success);
}

.check-list strong {
  color: var(--text-strong);
  font-weight: 650;
}

.platform-button {
  gap: 7px;
  background: transparent;
}

.platform-button svg {
  transition: transform 0.25s ease;
}

.platform-button:hover svg {
  transform: translateX(3px);
}

.queue-panel {
  position: relative;
  overflow: hidden;
  padding: 22px;
  border: 1px solid var(--border-strong);
  border-radius: 18px;
  background: linear-gradient(180deg, var(--surface), var(--surface-sunken));
  box-shadow: 0 32px 64px -40px var(--landing-shadow);
}

.queue-panel::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent, rgb(var(--accent-rgb) / 0.1), transparent);
  transform: translateY(-100%);
  animation: panel-sweep 7s ease-in-out 1.2s infinite;
  pointer-events: none;
}

.queue-head {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-soft);
}

.queue-kicker {
  display: block;
  margin-bottom: 4px;
  color: var(--text-subtle);
  font-size: 8.5px;
  font-weight: 750;
  letter-spacing: 1.3px;
}

.queue-head strong {
  font-size: 15px;
}

.queue-count {
  padding: 5px 10px;
  border-radius: 999px;
  background: var(--accent-soft);
  color: var(--accent-strong);
  font-size: 9.5px;
  font-weight: 700;
}

.queue-list {
  position: relative;
  z-index: 1;
  display: grid;
  gap: 8px;
  margin-top: 15px;
}

.queue-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 12px;
  border: 1px solid var(--border-soft);
  border-radius: 11px;
  background: var(--surface-raised);
  transition: transform 0.28s ease, border-color 0.28s ease, box-shadow 0.28s ease;
}

.queue-row:hover {
  transform: translateX(3px);
  border-color: var(--accent-border);
  box-shadow: 0 12px 24px -18px var(--landing-shadow);
}

.queue-avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  flex: 0 0 auto;
  border-radius: 9px;
  background: var(--accent-soft);
  color: var(--accent-strong);
}

.queue-main {
  flex: 1;
  min-width: 0;
}

.queue-main strong {
  display: block;
  font-size: 11px;
  letter-spacing: 0.2px;
}

.queue-main span {
  display: block;
  margin-top: 1px;
  overflow: hidden;
  color: var(--text-muted);
  font-size: 9.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.queue-amount {
  color: var(--text-strong);
  font-size: 10px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.queue-risk {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 7px;
  background: var(--success-soft-strong);
  color: var(--success-strong);
  font-size: 9.5px;
  font-weight: 750;
}

.queue-risk.risky {
  background: var(--danger-soft);
  color: var(--danger-strong);
}

.queue-status {
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 8.5px;
  font-weight: 700;
  letter-spacing: 0.2px;
}

.status-review { background: var(--warning-soft); color: var(--warning-deep); }
.status-duplicate { background: var(--danger-soft); color: var(--danger-strong); }
.status-clear { background: var(--success-soft); color: var(--success-strong); }

.queue-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--border-soft);
  color: var(--text-muted);
  font-size: 9.5px;
}

.queue-foot span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.queue-foot svg {
  color: var(--success);
}

/* ------------------------------------------------------------------ */
/* Process                                                             */
/* ------------------------------------------------------------------ */
.process {
  padding-block: 90px;
  background: var(--landing-process-bg);
}

.steps {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-top: 46px;
}

.step-line {
  position: absolute;
  top: 35px;
  left: 4%;
  right: 4%;
  height: 1px;
  background: var(--border-strong);
}

.step-line i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--accent), var(--accent-border));
  transform: scaleX(0);
  transform-origin: 0 50%;
  transition: transform 1.4s cubic-bezier(0.22, 1, 0.36, 1) 0.35s;
}

.steps.reveal-visible .step-line i {
  transform: scaleX(1);
}

.step-card {
  position: relative;
  padding-top: 62px;
}

.step-number {
  position: absolute;
  top: 0;
  left: 0;
  color: var(--text-faint);
  font-size: 10px;
  font-weight: 750;
  letter-spacing: 1px;
}

.step-icon {
  position: absolute;
  top: 18px;
  left: 0;
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border: 1px solid var(--border-strong);
  border-radius: 50%;
  background: var(--surface);
  color: var(--accent-strong);
  transition: background 0.3s ease, color 0.3s ease, transform 0.3s ease;
}

.step-card:hover .step-icon {
  background: var(--contrast-surface);
  color: var(--accent);
  transform: translateY(-2px);
}

.step-card h3 {
  margin: 0 0 9px;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -0.3px;
}

.step-card p {
  color: var(--text-muted);
  font-size: 12.5px;
  line-height: 1.8;
}

.step-tag {
  display: inline-flex;
  margin-top: 15px;
  padding: 5px 10px;
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  color: var(--text-subtle);
  font-size: 9px;
  font-weight: 650;
  letter-spacing: 0.3px;
}

/* ------------------------------------------------------------------ */
/* Metrics                                                             */
/* ------------------------------------------------------------------ */
.metrics {
  padding-block: 84px;
}

.metrics-panel {
  position: relative;
  overflow: hidden;
  padding: 40px 42px;
  border-radius: 22px;
  background: linear-gradient(145deg, var(--preview-shell-start), var(--preview-shell-end));
  color: var(--contrast-text);
  box-shadow: 0 40px 80px -46px var(--landing-shadow-strong);
}

.metrics-glow {
  position: absolute;
  top: -160px;
  right: -80px;
  width: 440px;
  height: 440px;
  border-radius: 50%;
  background: radial-gradient(circle, rgb(var(--accent-rgb) / 0.3), transparent 65%);
  filter: blur(20px);
  animation: glow-breathe 10s ease-in-out infinite alternate;
}

.metrics-head {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--contrast-border);
}

.metrics-note {
  color: var(--contrast-subtle);
  font-size: 9px;
  letter-spacing: 0.6px;
}

.metrics-grid {
  position: relative;
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  padding-top: 28px;
}

.metric strong {
  display: block;
  font-size: clamp(30px, 3.2vw, 42px);
  font-weight: 650;
  letter-spacing: -1.8px;
  font-variant-numeric: tabular-nums;
}

.metric span {
  display: block;
  max-width: 160px;
  margin-top: 8px;
  color: var(--contrast-muted);
  font-size: 11px;
  line-height: 1.55;
}

/* ------------------------------------------------------------------ */
/* Testimonial                                                         */
/* ------------------------------------------------------------------ */
.testimonial {
  padding-bottom: 84px;
}

.quote-card {
  position: relative;
  max-width: 880px;
  margin-inline: auto;
  padding: 44px 48px;
  border: 1px solid var(--border);
  border-radius: 20px;
  background: linear-gradient(170deg, var(--surface), var(--surface-sunken));
  text-align: center;
  box-shadow: 0 30px 60px -46px var(--landing-shadow);
}

.quote-mark {
  color: var(--accent-soft-text);
}

.quote-stars {
  display: flex;
  justify-content: center;
  gap: 3px;
  margin: 12px 0 18px;
  color: var(--accent);
}

.quote-stars svg {
  fill: currentColor;
}

.quote-card blockquote {
  max-width: 690px;
  margin: 0 auto;
  font-size: clamp(18px, 2.1vw, 24px);
  font-weight: 500;
  line-height: 1.5;
  letter-spacing: -0.5px;
}

.quote-author {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  margin-top: 26px;
  text-align: left;
}

.quote-avatar {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--contrast-surface);
  color: var(--accent);
  font-size: 10px;
  font-weight: 700;
}

.quote-author strong {
  display: block;
  font-size: 11.5px;
}

.quote-author span {
  display: block;
  margin-top: 2px;
  color: var(--text-muted);
  font-size: 10px;
}

/* ------------------------------------------------------------------ */
/* CTA                                                                 */
/* ------------------------------------------------------------------ */
.cta {
  padding-bottom: 88px;
}

.cta-panel {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 42px;
  overflow: hidden;
  padding: 52px;
  border-radius: 22px;
  background: var(--landing-dark-panel);
  color: var(--landing-dark-text);
}

.cta-glow {
  position: absolute;
  top: -220px;
  right: -100px;
  width: 520px;
  height: 520px;
  border-radius: 50%;
  background: radial-gradient(circle, rgb(var(--accent-rgb) / 0.38), transparent 66%);
  filter: blur(18px);
  animation: glow-breathe 9s ease-in-out infinite alternate;
}

.cta-copy {
  position: relative;
  max-width: 540px;
}

.cta-panel h2 {
  margin: 14px 0 12px;
  font-size: clamp(32px, 4vw, 48px);
  font-weight: 750;
  line-height: 1.1;
  letter-spacing: -2.2px;
}

.cta-panel p {
  color: var(--contrast-muted);
  font-size: 13.5px;
  line-height: 1.8;
}

.cta-actions {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 10px;
  min-width: 220px;
}

.cta-actions .orange-button {
  padding: 14px 20px;
}

.cta-ghost {
  padding: 13px 20px;
  border: 1px solid var(--contrast-border);
  border-radius: 8px;
  background: transparent;
  color: var(--contrast-text);
  font-size: 13px;
  font-weight: 600;
  transition: background 0.25s ease, border-color 0.25s ease;
}

.cta-ghost:hover {
  border-color: var(--preview-border-strong);
  background: var(--contrast-surface);
}

/* ------------------------------------------------------------------ */
/* Footer                                                              */
/* ------------------------------------------------------------------ */
.landing-footer {
  border-top: 1px solid var(--border);
  background: rgb(var(--surface-rgb) / 0.4);
}

.footer-inner {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 30px;
  padding-block: 40px;
}

.footer-brand p {
  margin-top: 11px;
  color: var(--text-muted);
  font-size: 11px;
}

.footer-links {
  display: flex;
  align-items: center;
  gap: 24px;
  font-size: 11.5px;
  color: var(--text-muted);
}

.footer-links a,
.footer-links button {
  border: 0;
  background: transparent;
  color: inherit;
  font-size: inherit;
  transition: color 0.2s ease;
}

.footer-links a:hover,
.footer-links button:hover {
  color: var(--accent);
}

.footer-copy {
  color: var(--text-muted);
  font-size: 10.5px;
}

/* ------------------------------------------------------------------ */
/* Reveal                                                              */
/* ------------------------------------------------------------------ */
.reveal {
  opacity: 0;
  transform: translateY(28px);
  transition:
    opacity 0.8s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.8s cubic-bezier(0.22, 1, 0.36, 1);
  will-change: opacity, transform;
}

.reveal-visible {
  opacity: 1;
  transform: none;
}

/* ------------------------------------------------------------------ */
/* Keyframes                                                           */
/* ------------------------------------------------------------------ */
@keyframes nav-in {
  from { opacity: 0; transform: translateY(-14px); }
  to { opacity: 1; transform: none; }
}

@keyframes fade-up {
  from { opacity: 0; transform: translateY(22px); }
  to { opacity: 1; transform: none; }
}

@keyframes visual-in {
  from { opacity: 0; transform: translateY(26px) scale(0.97); }
  to { opacity: 1; transform: none; }
}

@keyframes fade-in {
  to { opacity: 1; }
}

@keyframes draw-line {
  to { stroke-dashoffset: 0; }
}

@keyframes grow-bar {
  to { transform: scaleX(1); }
}

@keyframes pulse-ring {
  0% { opacity: 0.6; transform: scale(1); }
  70%, 100% { opacity: 0; transform: scale(3.4); }
}

@keyframes live-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

@keyframes dot-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

@keyframes float-y {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-9px); }
}

@keyframes glow-breathe {
  from { opacity: 0.65; transform: scale(0.94); }
  to { opacity: 1; transform: scale(1.06); }
}

@keyframes halo-drift {
  from { transform: translate3d(0, 0, 0) scale(1); }
  to { transform: translate3d(18px, 26px, 0) scale(1.08); }
}

@keyframes scroll-left {
  from { transform: translateX(0); }
  to { transform: translateX(-50%); }
}

@keyframes scroll-right {
  from { transform: translateX(-50%); }
  to { transform: translateX(0); }
}

@keyframes panel-sweep {
  0% { transform: translateY(-100%); }
  55%, 100% { transform: translateY(100%); }
}

/* ------------------------------------------------------------------ */
/* Responsive                                                          */
/* ------------------------------------------------------------------ */
@media (max-width: 1080px) {
  .hero-grid {
    grid-template-columns: 1fr;
    gap: 60px;
  }

  .hero-copy {
    max-width: 720px;
  }

  .hero-visual {
    width: min(600px, 100%);
    margin-inline: auto;
  }

  .platform {
    grid-template-columns: 1fr;
    gap: 44px;
  }

  .platform-copy {
    max-width: 620px;
  }

  .section-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .section-copy {
    max-width: 540px;
    padding-bottom: 0;
  }
}

@media (max-width: 860px) {
  .desktop-nav,
  .nav-actions > .nav-login {
    display: none;
  }

  .menu-toggle {
    display: grid;
  }

  .nav-actions {
    gap: 10px;
  }

  .nav-theme {
    width: 34px;
    height: 34px;
  }

  .nav-cta {
    display: none;
  }

  .metrics-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 26px 20px;
  }

  .steps {
    grid-template-columns: 1fr;
    gap: 30px;
  }

  .step-line {
    display: none;
  }

  .step-card {
    padding-top: 0;
    padding-left: 62px;
  }

  .step-number {
    top: 0;
  }

  .step-icon {
    top: 12px;
  }

  .cta-panel {
    flex-direction: column;
    align-items: flex-start;
    padding: 40px;
  }

  .cta-actions {
    width: 100%;
    flex-direction: row;
    flex-wrap: wrap;
  }

  .cta-actions > * {
    flex: 1;
  }
}

@media (max-width: 640px) {
  .nav-inner {
    height: 68px;
  }

  .brand {
    font-size: 14px;
  }

  .brand-mark {
    width: 30px;
    height: 30px;
    font-size: 18px;
  }

  .hero {
    padding-top: 54px;
  }

  .hero-grid {
    gap: 48px;
    padding-bottom: 48px;
  }

  .hero-copy h1 {
    letter-spacing: -2.2px;
  }

  .hero-description {
    font-size: 14px;
  }

  .hero-actions {
    flex-direction: column;
    align-items: stretch;
  }

  .hero-actions > * {
    width: 100%;
  }

  .hero-trust {
    align-items: flex-start;
  }

  .hero-trust p {
    max-width: 200px;
  }

  .preview-shell {
    padding: 9px;
    transform: none;
  }

  .hero-visual:hover .preview-shell {
    transform: none;
  }

  .preview-body {
    padding: 15px;
  }

  .preview-total {
    font-size: 30px;
  }

  .float-chip {
    display: none;
  }

  .capabilities,
  .process,
  .metrics {
    padding-block: 64px;
  }

  .platform {
    padding-block: 60px;
  }

  .cap-card {
    width: 276px;
  }

  .signal-card {
    width: 232px;
  }

  .queue-panel {
    padding: 16px;
  }

  .queue-amount {
    display: none;
  }

  .metrics-panel {
    padding: 28px 24px;
  }

  .metrics-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .metric strong {
    font-size: 28px;
  }

  .quote-card {
    padding: 32px 24px;
  }

  .cta {
    padding-bottom: 64px;
  }

  .cta-panel {
    padding: 30px 26px;
  }

  .cta-actions {
    flex-direction: column;
  }

  .footer-inner {
    flex-direction: column;
    gap: 22px;
    padding-block: 30px;
  }

  .footer-links {
    flex-wrap: wrap;
    gap: 14px 20px;
  }
}

/* ------------------------------------------------------------------ */
/* Theme transitions                                                   */
/* ------------------------------------------------------------------ */
.landing,
:where(.landing *) {
  transition-property: background-color, border-color, color, box-shadow;
  transition-duration: 0.25s;
  transition-timing-function: ease;
}

/* ------------------------------------------------------------------ */
/* Reduced motion                                                      */
/* ------------------------------------------------------------------ */
@media (prefers-reduced-motion: reduce) {
  .landing *,
  .landing *::before,
  .landing *::after {
    animation: none !important;
    transition-duration: 0.001ms !important;
    scroll-behavior: auto !important;
  }

  .marquee {
    overflow-x: auto;
  }

  .spark-line {
    stroke-dashoffset: 0 !important;
  }

  .spark-area,
  .spark-dot {
    opacity: 1 !important;
  }

  .risk-bar span,
  .step-line i {
    transform: none !important;
  }
}
</style>
