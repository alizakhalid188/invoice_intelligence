import { api } from './api'
import type { NotificationFeed } from './types'

export async function fetchNotifications(): Promise<NotificationFeed> {
  const { data } = await api.get<NotificationFeed>('/notifications')
  return data
}
