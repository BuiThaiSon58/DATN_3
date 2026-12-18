const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

export function sourcePdfUrl(documentId, page) {
  return `${API_URL}/api/documents/${encodeURIComponent(documentId)}/pdf#page=${page}`
}

export async function getProviders() {
  const response = await fetch(`${API_URL}/api/providers`)
  if (!response.ok) throw new Error('Không tải được danh sách mô hình')
  return response.json()
}

export async function uploadDocument(file) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_URL}/api/documents/upload`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    let detail = `Tải file thất bại (HTTP ${response.status})`
    try {
      const body = await response.json()
      detail = body.detail || detail
    } catch {
      // Giữ thông báo HTTP mặc định nếu response không phải JSON.
    }
    throw new Error(detail)
  }

  return response.json()
}

export async function streamChat({ messages, documentIds, provider, model, signal, onEvent }) {
  const response = await fetch(`${API_URL}/api/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      messages: messages.map(({ role, content }) => ({ role, content })),
      document_ids: documentIds,
      provider,
      model,
    }),
    signal,
  })

  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const body = await response.json()
      detail = body.detail || detail
    } catch {
      // Giữ lỗi HTTP mặc định.
    }
    throw new Error(detail)
  }

  if (!response.body) throw new Error('Trình duyệt không hỗ trợ streaming response')

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  const consume = (block) => {
    const dataLine = block.split('\n').find((line) => line.startsWith('data:'))
    if (!dataLine) return
    onEvent(JSON.parse(dataLine.slice(5).trim()))
  }

  while (true) {
    const { done, value } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    const blocks = buffer.split(/\r?\n\r?\n/)
    buffer = blocks.pop() || ''
    blocks.forEach(consume)
    if (done) break
  }
  if (buffer.trim()) consume(buffer)
}

