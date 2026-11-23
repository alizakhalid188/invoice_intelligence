import { api } from './api'
import type { RiskAnalysisResponse } from './types'

export async function fetchRiskAnalysis(): Promise<RiskAnalysisResponse> {
  const { data } = await api.get<RiskAnalysisResponse>('/risk/analysis')
  return data
}
