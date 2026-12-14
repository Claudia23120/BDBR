export interface FileRules {
  max_size_mb: number
  extensions: string[]
}

// Browsers often leave File.type empty (e.g. .heic), so fall back to the extension.
const MIME_BY_EXTENSION: Record<string, string> = {
  pdf: 'application/pdf',
  doc: 'application/msword',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  xls: 'application/vnd.ms-excel',
  xlsx: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  ppt: 'application/vnd.ms-powerpoint',
  pptx: 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  png: 'image/png',
  webp: 'image/webp',
  gif: 'image/gif',
  heic: 'image/heic',
}

export const extensionOf = (name: string) => {
  const dot = name.lastIndexOf('.')
  return dot < 0 ? '' : name.slice(dot + 1).toLowerCase()
}

/** "PDF", "XLSX"; long or missing extensions become "FILE" */
export const extLabel = (name: string) => {
  const ext = extensionOf(name).toUpperCase()
  return ext && ext.length <= 4 ? ext : 'FILE'
}

export const mimeFor = (file: { name: string; type: string }) =>
  MIME_BY_EXTENSION[extensionOf(file.name)] ?? file.type

/** "1,2 MB", "38 kB" */
export function formatSize(bytes: number): string {
  if (bytes >= 1_000_000) return `${(bytes / 1_000_000).toFixed(1).replace('.', ',')} MB`
  return `${Math.max(1, Math.round(bytes / 1000))} kB`
}

export type FileProblem = 'type' | 'size' | 'empty'

/** Quick check before uploading. The API validates again: this only saves a round trip. */
export function fileProblem(file: { name: string; size: number }, rules: FileRules): FileProblem | null {
  if (!rules.extensions.includes(extensionOf(file.name))) return 'type'
  if (file.size === 0) return 'empty'
  if (file.size > rules.max_size_mb * 1024 * 1024) return 'size'
  return null
}

/** "pdf, doc, docx" -> "PDF, Word, Excel…" is overkill: show the size limit only */
export const acceptAttr = (rules: FileRules) => rules.extensions.map((e) => `.${e}`).join(',')
