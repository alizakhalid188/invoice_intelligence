
<script setup lang="ts">
import { ArrowRight, ShieldCheck, ScanSearch, ChartNoAxesCombined, FileCheck2, CheckCircle2 } from 'lucide-vue-next'
import { useRouter } from 'vue-router'

const router = useRouter()

const features = [
  {
    icon: ScanSearch,
    title: 'Intelligent invoice analysis',
    description: 'Analyze invoice information and identify unusual patterns before payments are processed.',
  },
  {
    icon: ShieldCheck,
    title: 'Duplicate detection',
    description: 'Identify repeated invoice numbers and potential duplicate payments.',
  },
  {
    icon: ChartNoAxesCombined,
    title: 'AI-powered risk scoring',
    description: 'Use machine learning to assign risk scores and prioritize invoices for review.',
  },
  {
    icon: FileCheck2,
    title: 'Audit-ready insights',
    description: 'Give your finance team clearer information for faster and more informed decisions.',
  },
]

const steps = [
  ['01', 'Upload invoices', 'Import invoice records using CSV, Excel or PDF files.'],
  ['02', 'Analyze with AI', 'Our analysis pipeline checks patterns and calculates invoice risk.'],
  ['03', 'Review flagged records', 'Your audit team reviews suspicious invoices and records decisions.'],
]
</script>

<template>
  <div class="landing">
    <header class="landing-nav">
      <div class="page-container nav-inner">
        <RouterLink to="/" class="brand">
          <span class="brand-mark">I</span>
          <span>Invoice<span class="brand-light"> Intelligence</span></span>
        </RouterLink>

        <nav class="desktop-nav">
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
        </nav>

        <div class="nav-actions">
          <button class="nav-login" @click="router.push('/dashboard')">Sign in</button>
          <button class="orange-button" @click="router.push('/onboarding')">
            Onboard company <ArrowRight :size="16" />
          </button>
        </div>
      </div>
    </header>

    <main>
      <section class="hero-section">
        <div class="page-container hero-grid">
          <div class="hero-copy">
            <div class="eyebrow">
              <span class="eyebrow-dot"></span>
              INTELLIGENT FINANCIAL CONTROL
            </div>

            <h1>
              Every invoice tells a story.
              <span>Catch the suspicious ones.</span>
            </h1>

            <p class="hero-description">
              Bring clarity to your invoice auditing process.
              Identify duplicate records, detect unusual patterns
              and make smarter financial decisions with machine learning.
            </p>

            <div class="hero-actions">
              <button class="orange-button" @click="router.push('/onboarding')">
                Onboard your company <ArrowRight :size="17" />
              </button>
              <a href="#how-it-works" class="outline-button">See how it works</a>
            </div>

            <div class="hero-trust">
              <div class="trust-icons">
                <span><ShieldCheck :size="16" /></span>
                <span><CheckCircle2 :size="16" /></span>
              </div>
              <p>Designed for smarter financial auditing</p>
            </div>
          </div>

          <div class="hero-visual">
            <div class="visual-topline">
              <span>INTELLIGENCE OVERVIEW</span>
              <span class="live-indicator">● SYSTEM PREVIEW</span>
            </div>

            <div class="visual-heading">
              <div>
                <span class="visual-label">TOTAL INVOICES</span>
                <h2>2,480</h2>
              </div>
              <span class="visual-period">Product preview</span>
            </div>

            <div class="visual-stats">
              <div class="visual-stat">
                <span>Flagged records</span>
                <strong>128</strong>
                <small>Requires review</small>
              </div>
              <div class="visual-stat">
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
              <div class="risk-bar">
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

            <div class="visual-alert">
              <span class="alert-symbol"><ShieldCheck :size="18" /></span>
              <div>
                <strong>Risk analysis preview</strong>
                <p>Flagged invoices are ready for human review.</p>
              </div>
              <ArrowRight :size="17" />
            </div>
          </div>
        </div>
      </section>

      <section class="stats-strip">
        <div class="page-container stats-grid">
          <div><strong>01</strong><span>Centralized invoice management</span></div>
          <div><strong>02</strong><span>Machine learning risk analysis</span></div>
          <div><strong>03</strong><span>Duplicate invoice detection</span></div>
          <div><strong>04</strong><span>Human-led audit decisions</span></div>
        </div>
      </section>

      <section id="features" class="features-section page-container">
        <div class="section-heading">
          <span class="section-kicker">THE PLATFORM</span>
          <h2>Financial clarity starts with <em>better visibility.</em></h2>
          <p>Tools that help finance teams move from manual checking to informed invoice review.</p>
        </div>

        <div class="features-grid">
          <article v-for="feature in features" :key="feature.title" class="feature-card">
            <div class="feature-icon"><component :is="feature.icon" :size="22" /></div>
            <h3>{{ feature.title }}</h3>
            <p>{{ feature.description }}</p>
            <span class="feature-arrow"><ArrowRight :size="17" /></span>
          </article>
        </div>
      </section>

      <section id="how-it-works" class="process-section">
        <div class="page-container process-inner">
          <div class="section-heading process-heading">
            <span class="section-kicker">A SIMPLE WORKFLOW</span>
            <h2>From raw records to <em>clear decisions.</em></h2>
            <p>A straightforward process that supports your existing financial review workflow.</p>
          </div>

          <div class="steps-grid">
            <article v-for="step in steps" :key="step[0]" class="step-card">
              <span class="step-number">{{ step[0] }}</span>
              <h3>{{ step[1] }}</h3>
              <p>{{ step[2] }}</p>
            </article>
          </div>
        </div>
      </section>

      <section id="about" class="cta-section page-container">
        <div class="cta-panel">
          <div>
            <span class="section-kicker">TAKE CONTROL</span>
            <h2>Make every invoice <em>count.</em></h2>
            <p>Explore a smarter way to organize, analyze and review invoice records.</p>
          </div>
          <button class="orange-button" @click="router.push('/onboarding')">
            Onboard your company <ArrowRight :size="17" />
          </button>
        </div>
      </section>
    </main>

    <footer class="landing-footer">
      <div class="page-container footer-inner">
        <RouterLink to="/" class="brand">
          <span class="brand-mark">I</span>
          <span>Invoice<span class="brand-light"> Intelligence</span></span>
        </RouterLink>
        <p>Intelligent invoice auditing and financial insights.</p>
        <span>© 2026 Invoice Intelligence</span>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.landing { background: var(--cream); overflow: hidden; }
.landing-nav { height: 82px; border-bottom: 1px solid #e5ddcf; }
.nav-inner, .nav-actions, .desktop-nav, .brand, .hero-actions, .hero-trust, .trust-icons, .visual-topline, .risk-panel-heading, .footer-inner { display: flex; align-items: center; }
.nav-inner { height: 100%; justify-content: space-between; }
.brand { gap: 10px; font-size: 17px; font-weight: 750; letter-spacing: -.6px; }
.brand-mark { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 9px; background: var(--charcoal); color: var(--orange); font-size: 21px; }
.brand-light { font-weight: 400; }
.desktop-nav { gap: 34px; color: #625e56; font-size: 13px; }
.desktop-nav a:hover, .nav-login:hover { color: var(--orange); }
.nav-actions { gap: 20px; }
.nav-login { border: 0; background: transparent; font-size: 13px; font-weight: 600; }
.hero-section { padding: 92px 0 100px; }
.hero-grid { display: grid; grid-template-columns: 1fr 1fr; align-items: center; gap: 65px; }
.eyebrow, .section-kicker { color: #a45c32; font-size: 10px; font-weight: 750; letter-spacing: 1.8px; }
.eyebrow { display: flex; align-items: center; gap: 9px; }
.eyebrow-dot { width: 8px; height: 8px; background: var(--orange); border-radius: 50%; }
.hero-copy h1 { max-width: 620px; margin: 24px 0 22px; font-size: clamp(42px, 5vw, 67px); line-height: 1.06; letter-spacing: -3.5px; font-weight: 750; }
.hero-copy h1 span { display: block; color: var(--orange); }
.hero-description { max-width: 500px; color: var(--muted); font-size: 15px; line-height: 1.9; }
.hero-actions { gap: 12px; margin-top: 30px; flex-wrap: wrap; }
.hero-trust { gap: 12px; margin-top: 38px; }
.hero-trust p { color: var(--muted); font-size: 11px; }
.trust-icons { padding-left: 6px; }
.trust-icons span { display: grid; place-items: center; width: 29px; height: 29px; margin-left: -6px; border: 2px solid var(--cream); border-radius: 50%; background: #dfd5c5; color: var(--charcoal); }
.hero-visual { padding: 27px; border-radius: 15px; background: var(--charcoal); color: #f8f3e9; box-shadow: 0 28px 70px #19191620; transform: rotate(1deg); }
.visual-topline { justify-content: space-between; color: #a9a399; font-size: 9px; letter-spacing: 1.4px; }
.live-indicator { color: #b6c59c; }
.visual-heading { display: flex; justify-content: space-between; align-items: end; margin: 33px 0 24px; }
.visual-label { color: #aaa49a; font-size: 10px; letter-spacing: 1px; }
.visual-heading h2 { margin: 7px 0 0; font-size: 42px; letter-spacing: -2px; }
.visual-period { padding: 7px 10px; border: 1px solid #45443e; border-radius: 5px; color: #aaa49a; font-size: 10px; }
.visual-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.visual-stat { padding: 17px; border: 1px solid #3a3933; border-radius: 9px; background: #24241f; }
.visual-stat span, .visual-stat small { display: block; color: #aaa49a; font-size: 10px; }
.visual-stat strong { display: block; margin: 9px 0 4px; font-size: 25px; }
.risk-panel { margin-top: 17px; padding: 18px; border: 1px solid #3a3933; border-radius: 9px; }
.risk-panel-heading { justify-content: space-between; font-size: 11px; }
.risk-panel-heading span { color: #99948a; font-size: 9px; }
.risk-bar { display: flex; height: 8px; gap: 3px; margin: 17px 0 12px; overflow: hidden; border-radius: 8px; }
.risk-bar span { display: block; }
.risk-low { flex: 65; background: #78916a; }
.risk-medium { flex: 23; background: #d99a36; }
.risk-high { flex: 12; background: #c94b3c; }
.risk-legend { display: flex; justify-content: space-between; color: #aaa49a; font-size: 9px; }
.risk-legend b { color: #f8f3e9; margin-left: 3px; }
.visual-alert { display: flex; align-items: center; gap: 12px; margin-top: 16px; padding: 14px; border-radius: 8px; background: #34332d; }
.alert-symbol { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 8px; background: #51402e; color: #f1a16b; }
.visual-alert div { flex: 1; }
.visual-alert strong { font-size: 11px; }
.visual-alert p { margin: 4px 0 0; color: #aaa49a; font-size: 9px; }
.stats-strip { border-block: 1px solid #e3dacb; }
.stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); padding: 27px 0; gap: 20px; }
.stats-grid div { display: flex; flex-direction: column; gap: 7px; }
.stats-grid strong { color: var(--orange); font-size: 20px; }
.stats-grid span { color: var(--muted); font-size: 11px; }
.features-section { padding-block: 100px; }
.section-heading { max-width: 650px; margin-bottom: 42px; }
.section-heading h2, .cta-panel h2 { margin: 15px 0; font-size: clamp(32px, 4vw, 47px); line-height: 1.15; letter-spacing: -2px; }
.section-heading h2 em, .cta-panel h2 em { color: var(--orange); font-style: normal; }
.section-heading p, .cta-panel p { color: var(--muted); font-size: 14px; line-height: 1.8; }
.features-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px; }
.feature-card { position: relative; min-height: 235px; padding: 24px; border: 1px solid #e5dccd; border-radius: 12px; background: #faf7f0; transition: .2s; }
.feature-card:hover { transform: translateY(-5px); border-color: #e7a17a; }
.feature-icon { display: grid; place-items: center; width: 43px; height: 43px; border-radius: 10px; background: #f3e3d6; color: #bd642e; }
.feature-card h3 { margin: 24px 0 10px; font-size: 15px; }
.feature-card p { color: var(--muted); font-size: 12px; line-height: 1.8; }
.feature-arrow { position: absolute; right: 22px; bottom: 20px; color: var(--orange); }
.process-section { padding-block: 90px; background: #e9e1d4; }
.process-heading { max-width: 580px; }
.steps-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
.step-card { padding: 28px; border-top: 1px solid #cfc3b1; }
.step-number { color: var(--orange); font-size: 13px; font-weight: 750; }
.step-card h3 { margin: 24px 0 9px; font-size: 18px; }
.step-card p { color: var(--muted); font-size: 13px; line-height: 1.8; }
.cta-section { padding-block: 85px; }
.cta-panel { display: flex; align-items: center; justify-content: space-between; gap: 30px; padding: 48px; border-radius: 16px; background: var(--charcoal); color: var(--off-white); }
.cta-panel h2 { max-width: 500px; }
.cta-panel p { color: #aaa49a; }
.landing-footer { border-top: 1px solid #e3dacb; }
.footer-inner { min-height: 90px; justify-content: space-between; gap: 20px; }
.footer-inner p, .footer-inner > span { color: var(--muted); font-size: 11px; }
@media (max-width: 900px) {
  .hero-grid { grid-template-columns: 1fr; gap: 45px; }
  .hero-copy { max-width: 700px; }
  .hero-visual { max-width: 650px; width: 100%; margin-inline: auto; }
  .features-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 640px) {
  .landing-nav { height: 70px; }
  .desktop-nav, .nav-login { display: none; }
  .nav-actions .orange-button { padding: 10px 12px; font-size: 11px; }
  .brand { font-size: 14px; }
  .hero-section { padding: 65px 0; }
  .hero-copy h1 { letter-spacing: -2px; }
  .hero-visual { padding: 18px; transform: none; }
  .stats-grid { grid-template-columns: repeat(2, 1fr); }
  .features-grid, .steps-grid { grid-template-columns: 1fr; }
  .features-section, .process-section { padding-block: 65px; }
  .cta-panel { align-items: flex-start; flex-direction: column; padding: 30px; }
  .footer-inner { align-items: flex-start; flex-direction: column; padding-block: 25px; }
}
</style>
