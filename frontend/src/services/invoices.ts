import { api } from './api'
import type {
  InvoiceListResponse,
  InvoiceQuery,
  UploadResponse,
  UploadResult,
} from './types'

export async function fetchInvoices(
  query: InvoiceQuery = {},
): Promise<InvoiceListResponse> {
  const { data } = await api.get<InvoiceListResponse>('/invoices', {
    params: query,
  })

  return data
}

export async function uploadInvoiceFile(
  file: File,
  onProgress?: (percent: number) => void,
): Promise<UploadResult> {
  const form = new FormData()
  form.append('file', file)

  const { data } = await api.post<UploadResponse>('/invoices/upload', form, {
    timeout: 300_000,
    onUploadProgress: (event) => {
      if (!event.total) return

      onProgress?.(Math.round((event.loaded / event.total) * 100))
    },
  })

  return data.data
}
