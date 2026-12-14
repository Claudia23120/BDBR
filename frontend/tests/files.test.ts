import { describe, expect, it } from 'vitest'

import { extLabel, extensionOf, fileProblem, formatSize, mimeFor } from '../utils/files'

const rules = { max_size_mb: 25, extensions: ['pdf', 'docx', 'png', 'heic'] }

describe('files', () => {
  it('reads extensions in lower case', () => {
    expect(extensionOf('Pla.PDF')).toBe('pdf')
    expect(extensionOf('noext')).toBe('')
    expect(extLabel('esquema.pdf')).toBe('PDF')
    expect(extLabel('archive.verylongext')).toBe('FILE')
  })

  it('formats sizes like the prototype', () => {
    expect(formatSize(1_258_000)).toBe('1,3 MB')
    expect(formatSize(38_000)).toBe('38 kB')
    expect(formatSize(10)).toBe('1 kB')
  })

  it('falls back to the extension when the browser gives no MIME type', () => {
    expect(mimeFor({ name: 'foto.heic', type: '' })).toBe('image/heic')
    expect(mimeFor({ name: 'pla.pdf', type: 'application/octet-stream' })).toBe('application/pdf')
  })

  it('flags files before uploading', () => {
    expect(fileProblem({ name: 'a.pdf', size: 1000 }, rules)).toBeNull()
    expect(fileProblem({ name: 'a.exe', size: 1000 }, rules)).toBe('type')
    expect(fileProblem({ name: 'a.pdf', size: 0 }, rules)).toBe('empty')
    expect(fileProblem({ name: 'a.pdf', size: 25 * 1024 * 1024 + 1 }, rules)).toBe('size')
    expect(fileProblem({ name: 'a.pdf', size: 25 * 1024 * 1024 }, rules)).toBeNull()
  })
})
