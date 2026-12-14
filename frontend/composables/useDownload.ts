// Downloads a file from the API. The endpoint needs the bearer token, so a plain
// <a href> would not work: fetch it as a blob and trigger the browser download.
export function useDownload() {
  const api = useApi()

  return async function download(path: string, query: Record<string, string | undefined> = {}) {
    const blob = await api<Blob>(path, { query, responseType: 'blob' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = path.endsWith('.ics') ? 'bdbr.ics' : 'download'
    link.click()
    URL.revokeObjectURL(url)
  }
}
