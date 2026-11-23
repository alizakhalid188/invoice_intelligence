import { api } from './api'
import type { ModelPerformanceResponse } from './types'

export async function fetchModelPerformance(): Promise<ModelPerformanceResponse> {
  const { data } = await api.get<ModelPerformanceResponse>('/models/performance')
  return data
}
