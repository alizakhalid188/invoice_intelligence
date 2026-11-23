import { api } from './api'
import type { DashboardOverview } from './types'

export async function fetchDashboardOverview(): Promise<DashboardOverview> {
  const { data } = await api.get<DashboardOverview>('/dashboard/overview')
  return data
}
