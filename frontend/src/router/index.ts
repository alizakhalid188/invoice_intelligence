
import { createRouter, createWebHistory } from 'vue-router'

import LandingView from '../views/LandingView.vue'
import OnboardingView from '../views/OnboardingView.vue'
import DashboardLayout from '../components/layout/DashboardLayout.vue'

import OverviewView from '../views/OverviewView.vue'
import InvoicesView from '../views/InvoicesView.vue'
import UploadView from '../views/UploadView.vue'
import RiskAnalysisView from '../views/RiskAnalysisView.vue'
import VendorsView from '../views/VendorsView.vue'
import ModelPerformanceView from '../views/ModelPerformanceView.vue'
import AuditReviewsView from '../views/AuditReviewsView.vue'
import NotificationsView from '../views/NotificationsView.vue'
import ProfileView from '../views/ProfileView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'landing',
      component: LandingView,
    },
    {
      path: '/onboarding',
      name: 'onboarding',
      component: OnboardingView,
    },
    {
      path: '/dashboard',
      component: DashboardLayout,
      children: [
        { path: '', name: 'overview', component: OverviewView },
        { path: 'invoices', name: 'invoices', component: InvoicesView },
        { path: 'upload', name: 'upload', component: UploadView },
        { path: 'risk-analysis', name: 'risk-analysis', component: RiskAnalysisView },
        { path: 'vendors', name: 'vendors', component: VendorsView },
        { path: 'model-performance', name: 'model-performance', component: ModelPerformanceView },
        { path: 'audit-reviews', name: 'audit-reviews', component: AuditReviewsView },
        { path: 'notifications', name: 'notifications', component: NotificationsView },
        { path: 'profile', name: 'profile', component: ProfileView },
      ],
    },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

export default router
