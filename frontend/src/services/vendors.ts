import { api } from './api'
import type {
  Vendor,
  VendorInput,
  VendorListResponse,
  VendorVerification,
} from './types'

export interface VendorQuery {
  search?: string
  status?: string
  limit?: number
  offset?: number
}

export interface VendorLookup {
  vendor_name?: string
  tax_number?: string
  email?: string
}

export async function fetchVendors(
  query: VendorQuery = {},
): Promise<VendorListResponse> {
  const { data } = await api.get<VendorListResponse>('/vendors', {
    params: query,
  })

  return data
}

export async function createVendor(payload: VendorInput): Promise<Vendor> {
  const { data } = await api.post<Vendor>('/vendors', payload)
  return data
}

export async function updateVendor(
  id: number,
  payload: Partial<VendorInput>,
): Promise<Vendor> {
  const { data } = await api.patch<Vendor>(`/vendors/${id}`, payload)
  return data
}

export async function deleteVendor(id: number): Promise<void> {
  await api.delete(`/vendors/${id}`)
}

export async function verifyVendor(
  lookup: VendorLookup,
): Promise<VendorVerification> {
  const { data } = await api.get<VendorVerification>('/vendors/verify', {
    params: lookup,
  })

  return data
}
