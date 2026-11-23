import { api } from './api'
import type {
  AuditHistoryResponse,
  AuditQueueQuery,
  AuditQueueResponse,
  AuditReview,
  AuditReviewInput,
} from './types'

export async function fetchAuditQueue(
  query: AuditQueueQuery = {},
): Promise<AuditQueueResponse> {
  const { data } = await api.get<AuditQueueResponse>('/audit-reviews', {
    params: query,
  })

  return data
}

export async function fetchAuditHistory(
  limit = 25,
  offset = 0,
): Promise<AuditHistoryResponse> {
  const { data } = await api.get<AuditHistoryResponse>('/audit-reviews/history', {
    params: { limit, offset },
  })

  return data
}

export async function recordAuditReview(
  payload: AuditReviewInput,
): Promise<AuditReview> {
  const { data } = await api.post<AuditReview>('/audit-reviews', payload)
  return data
}
