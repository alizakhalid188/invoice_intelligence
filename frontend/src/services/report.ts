export interface ReportColumn<T> {
  label: string
  value: (row: T) => string | number | boolean | null | undefined
}

export function escapeCsvCell(value: unknown): string {
  if (value === null || value === undefined) return ''

  const text = String(value).replace(/"/g, '""')

  return /[",\n\r]/.test(text) ? `"${text}"` : text
}

export function buildCsv<T>(
  columns: ReportColumn<T>[],
  rows: T[],
): string {
  const header = columns.map((column) => escapeCsvCell(column.label)).join(',')
  const body = rows.map((row) =>
    columns.map((column) => escapeCsvCell(column.value(row))).join(','),
  )

  return [header, ...body].join('\r\n')
}

export function downloadBlob(
  filename: string,
  content: string,
  mimeType: string,
): void {
  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')

  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)

  URL.revokeObjectURL(url)
}

export function downloadCsv<T>(
  filename: string,
  columns: ReportColumn<T>[],
  rows: T[],
): void {
  downloadBlob(filename, buildCsv(columns, rows), 'text/csv')
}

export function downloadJson(filename: string, data: unknown): void {
  downloadBlob(filename, JSON.stringify(data, null, 2), 'application/json')
}

export function timestampedFilename(prefix: string, extension: string): string {
  const stamp = new Date()
    .toISOString()
    .slice(0, 19)
    .replace(/[:T]/g, '-')

  return `${prefix}-${stamp}.${extension}`
}
