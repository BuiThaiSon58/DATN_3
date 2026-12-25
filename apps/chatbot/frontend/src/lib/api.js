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
  await initializeBrowser()
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_URL}/api/documents/upload?background=true`, {
    method: 'POST',
    credentials: 'include',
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

async function documentRequest(path, options) {
  await initializeBrowser()
  const url = `${API_URL}/api/documents${path ? '/' + path : ''}`
  const response = await fetch(url, { credentials: 'include', ...options })
  if (response.status === 204 || (options?.method === 'DELETE' && response.status === 404)) return
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || 'Không thể đọc dữ liệu PDF.')
  }
  return response.json()
}

export const listDocuments = (signal) => documentRequest('', { signal, cache: 'no-store' })
export const removeDocument = (id) => documentRequest(encodeURIComponent(id), { method: 'DELETE' })
export const loadSample = () => documentRequest('sample/fpt', { method: 'POST' })
export const getPeriods = (id, signal) => documentRequest(`${encodeURIComponent(id)}/sgstr`, { signal })

async function session(path, options) {
  if (path) await initializeBrowser()
  const response = await fetch(`${API_URL}/api/v1/chats${path}`, { credentials: 'include', cache: 'no-store', ...options })
  if (!response.ok) throw new Error('Không đồng bộ được hội thoại. Hãy tải lại lịch sử.')
  return response.status === 204 ? null : response.json()
}

// Serialize the first cookie-setting request even under React StrictMode.
let bootstrap
function initializeBrowser() {
  return bootstrap ??= session('').catch(error => {
    bootstrap = undefined
    throw error
  })
}
export const listChats = () => bootstrap ? initializeBrowser().then(() => session('')) : initializeBrowser()
export const createChat = () => session('/new', { method: 'POST' })
export const readChat = id => session('/' + encodeURIComponent(id))
export const deleteChat = id => session('/' + encodeURIComponent(id), { method: 'DELETE' })
export const renameChat = (id, title) => session('/' + encodeURIComponent(id) + '/title?new_title=' + encodeURIComponent(title), { method: 'PATCH' })

export async function streamChat({ sessionId, requestId, revision, messages, documentIds, provider, model, sgstr, signal, onEvent }) {
  await initializeBrowser()
  const path = sessionId ? '/api/v1/chats/' + encodeURIComponent(sessionId) + '/message/stream' : '/api/chat/stream'
  const response = await fetch(API_URL + path, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({
      ...(sessionId ? { message: messages.at(-1).content, request_id: requestId, revision }
        : { messages: messages.map(({ role, content }) => ({ role, content })) }),
      document_ids: documentIds,
      web_search: 'auto',
      sgstr,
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

