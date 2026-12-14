import type { EventFile } from '~/types/events'

export type UploadFailure = { name: string; reason: FileProblem | 'upload' | 'storage' }

// Rules are fetched once per session (same for every event).
export function useFiles() {
  const api = useApi()
  const rules = useState<FileRules | null>('file-rules', () => null)

  async function loadRules() {
    if (!rules.value) rules.value = await api<FileRules>('/files/rules').catch(() => null)
    return rules.value
  }

  /**
   * Browser -> R2 directly with a presigned URL; the API only signs and then verifies.
   * Returns null on success, or the reason it failed.
   */
  async function upload(eventId: string, file: File): Promise<UploadFailure['reason'] | null> {
    const current = await loadRules()
    const problem = current && fileProblem(file, current)
    if (problem) return problem

    const type = mimeFor(file)
    try {
      const signed = await api<{ file_id: string; upload_url: string; headers: Record<string, string> }>(
        `/events/${eventId}/files/presign`,
        { method: 'POST', body: { filename: file.name, content_type: type, size: file.size } },
      )
      const put = await fetch(signed.upload_url, { method: 'PUT', headers: signed.headers, body: file })
      if (!put.ok) return 'upload'
      await api<EventFile>(`/events/${eventId}/files/${signed.file_id}/confirm`, { method: 'POST' })
      return null
    } catch (e: any) {
      return e?.statusCode === 503 ? 'storage' : 'upload'
    }
  }

  async function downloadFile(eventId: string, fileId: string) {
    const { url } = await api<{ url: string }>(`/events/${eventId}/files/${fileId}/download`)
    window.location.href = url // the URL forces "attachment", so the page stays put
  }

  return { rules, loadRules, upload, downloadFile }
}
