export interface Company {
  id: number
  company_name: string
  slug: string
  contact_name: string
  email: string

  phone: string | null
  website: string | null
  industry: string | null
  registration_number: string | null
  tax_number: string | null
  country: string | null
  address: string | null
  monthly_invoice_volume: string | null

  status: string
  onboarded_at: string
  created_at: string
}

export interface CompanyOnboardPayload {
  company_name: string
  contact_name: string
  email: string
  password: string
  phone?: string | null
  website?: string | null
  industry?: string | null
  registration_number?: string | null
  tax_number?: string | null
  country?: string | null
  address?: string | null
  monthly_invoice_volume?: string | null
}

export interface AuthResponse {
  access_token: string
  token_type: string
  company: Company
}

export type RiskLevel = 'Low' | 'Medium' | 'High'

export interface RiskDistributionItem {
  level: RiskLevel | string
  count: number
}

export interface DashboardOverview {
  company: Company
  total_invoices: number
  total_amount: number
  average_risk_score: number
  pending_invoices: number
  overdue_invoices: number
  risk_distribution: RiskDistributionItem[]
  company_review_count: number
  last_review_at: string | null
}

export interface Invoice {
  id: number
  vendor_name: string
  vendor_email: string | null
  tax_number: string | null
  invoice_number: string
  invoice_date: string
  due_date: string | null
  amount: number
  tax_amount: number
  status: string
  is_duplicate: boolean
  risk_score: number | null
  risk_level: string | null
  prediction: string | null
  model_used: string | null
  risk_indicators: string[] | null
  vendor_registered: boolean | null
  is_fraud: boolean | null
  created_at: string
}

export interface InvoiceListResponse {
  total: number
  limit: number
  offset: number
  items: Invoice[]
}

export interface InvoiceQuery {
  limit?: number
  offset?: number
  status?: string
  risk_level?: string
  vendor?: string
  search?: string
}

export interface UploadPrediction {
  invoice_id: number | null
  vendor_name: string
  invoice_number: string
  invoice_date: string
  due_date: string | null
  amount: number
  tax_amount: number
  prediction: string
  risk_probability: number
  risk_score: number
  risk_level: string
  risk_indicators: string[]
  model_used: string
  vendor_registered: boolean
  vendor_status: VendorStatus | null
  vendor_matched_on: VendorMatchField | null
}

export interface UploadIssue {
  row: number
  invoice_number?: string
  reason: string
}

export interface UploadResult {
  total_records: number
  imported: number
  duplicates_count: number
  invalid_count: number
  high_risk_count: number
  medium_risk_count: number
  low_risk_count: number
  registered_vendor_count: number
  unregistered_vendor_count: number
  duplicates: UploadIssue[]
  invalid_records: UploadIssue[]
  predictions: UploadPrediction[]
}

export interface UploadResponse {
  status: string
  message: string
  data: UploadResult
}

export type VendorStatus = 'active' | 'inactive' | 'blocked'

export type VendorMatchField = 'name' | 'tax_number' | 'email'

export interface Vendor {
  id: number
  vendor_name: string
  email: string | null
  tax_number: string | null
  status: VendorStatus
  notes: string | null
  created_at: string
  updated_at: string
}

export interface VendorInput {
  vendor_name: string
  email?: string | null
  tax_number?: string | null
  status?: VendorStatus
  notes?: string | null
}

export interface VendorListResponse {
  total: number
  limit: number
  offset: number
  items: Vendor[]
  status_counts: Record<VendorStatus, number>
}

export interface VendorVerification {
  registered: boolean
  is_trusted: boolean
  matched_on: VendorMatchField | null
  status: VendorStatus | null
  vendor_id: number | null
  vendor: Vendor | null
  indicators: string[]
}

export type AuditDecision = 'approved' | 'rejected' | 'flagged'

export interface AuditReview {
  id: number
  invoice_id: number
  decision: AuditDecision
  comments: string | null
  reviewed_at: string | null
}

export interface AuditQueueItem {
  invoice: Invoice
  review: AuditReview | null
}

export interface AuditStats {
  total: number
  needs_review: number
  reviewed: number
  high_risk: number
  medium_risk: number
  approved: number
  rejected: number
  flagged: number
}

export interface AuditQueueResponse {
  total: number
  limit: number
  offset: number
  stats: AuditStats
  items: AuditQueueItem[]
}

export interface AuditHistoryResponse {
  total: number
  limit: number
  offset: number
  items: AuditQueueItem[]
}

export interface AuditQueueQuery {
  status?: 'needs_review' | 'reviewed' | 'all'
  risk_level?: string
  search?: string
  limit?: number
  offset?: number
}

export interface AuditReviewInput {
  invoice_id: number
  decision: AuditDecision
  comments?: string | null
}

export interface ModelMetrics {
  accuracy: number | null
  precision: number | null
  recall: number | null
  f1_score: number | null
  roc_auc: number | null
  pr_auc: number | null
  confusion_matrix: number[][] | null
  test_rows: number | null
  test_fraud_rows: number | null
  test_normal_rows: number | null
}

export interface ModelInfo {
  key: string
  name: string
  algorithm: string
  description: string
  status: 'available' | 'metrics_unavailable' | 'missing' | 'unreadable'
  features: string[]
  trained_at: string | null
  dataset: string | null
  rows: number | null
  fraud_rows: number | null
  metrics: ModelMetrics | null
}

export interface ModelUsageItem {
  key: string
  name: string
  count: number
}

export interface LiveModelPerformance {
  total_scored_invoices: number
  model_usage: ModelUsageItem[]
  labeled_invoices: number
  labeled_correct: number
  labeled_accuracy: number | null
  audited_invoices: number
  resolved_reviews: number
  audit_correct: number
  audit_accuracy: number | null
  high_risk_invoices: number
  unreviewed_high_risk: number
}

export interface ModelPerformanceResponse {
  primary_model: string
  models: ModelInfo[]
  live: LiveModelPerformance
}

export interface RiskDistributionPoint {
  level: string
  count: number
}

export interface RiskIndicatorCount {
  indicator: string
  count: number
}

export interface VendorRiskItem {
  vendor_name: string
  invoice_count: number
  high_risk_count: number
  average_risk_score: number
  total_amount: number
}

export interface RiskTrendPoint {
  month: string
  label: string
  invoice_count: number
  high_risk_count: number
  average_risk_score: number
}

export interface RiskAnalysisResponse {
  total_invoices: number
  scored_invoices: number
  average_risk_score: number
  high_risk_count: number
  medium_risk_count: number
  low_risk_count: number
  total_amount: number
  high_risk_amount: number
  distribution: RiskDistributionPoint[]
  indicators: RiskIndicatorCount[]
  vendors: VendorRiskItem[]
  top_invoices: Invoice[]
  trend: RiskTrendPoint[]
}

export type NotificationType =
  | 'risk'
  | 'audit'
  | 'overdue'
  | 'vendor'
  | 'duplicates'
  | 'model'
  | 'system'

export type NotificationSeverity = 'critical' | 'warning' | 'info' | 'success'

export interface NotificationItem {
  id: string
  type: NotificationType
  severity: NotificationSeverity
  title: string
  message: string
  count: number
  action_path: string | null
  created_at: string | null
}

export interface NotificationFeed {
  generated_at: string
  total: number
  critical_count: number
  warning_count: number
  info_count: number
  success_count: number
  items: NotificationItem[]
}
