const CHATS_KEY = 'ui-datn-chats-v1'
const ACTIVE_KEY = 'ui-datn-active-chat-v1'
const DOCUMENTS_KEY = 'ui-datn-documents-v1'

export function loadDocuments() {
  try {
    const value = JSON.parse(localStorage.getItem(DOCUMENTS_KEY))
    return Array.isArray(value) ? value : []
  } catch {
    return []
  }
}

export function saveDocuments(documents) {
  try {
    localStorage.setItem(DOCUMENTS_KEY, JSON.stringify(documents))
  } catch (error) {
    console.warn('Không thể lưu danh sách tài liệu:', error)
  }
}

export function newId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

export function createConversation() {
  const now = new Date().toISOString()
  return {
    id: newId(),
    title: 'Cuộc trò chuyện mới',
    createdAt: now,
    updatedAt: now,
    messages: [],
    logs: [],
  }
}

const normalizeLog = (log) => ({
  id: typeof log.id === 'string' ? log.id : newId(),
  requestId: typeof log.requestId === 'string' ? log.requestId : '',
  stage: typeof log.stage === 'string' ? log.stage : 'trace',
  type: typeof log.type === 'string' ? log.type : 'info',
  title: typeof log.title === 'string' ? log.title : 'Sự kiện xử lý',
  detail: typeof log.detail === 'string' ? log.detail : '',
  source: typeof log.source === 'string' ? log.source : 'Hệ thống',
  createdAt: log.createdAt || new Date().toISOString(),
})

export function loadConversations() {
  try {
    const value = JSON.parse(localStorage.getItem(CHATS_KEY))
    if (Array.isArray(value) && value.length) {
      const normalized = value
        .filter((item) => item && typeof item === 'object')
        .map((item) => ({
          sessionId: item.sessionId,
          revision: item.revision,
          legacyCount: item.legacyCount || 0,
          id: typeof item.id === 'string' ? item.id : newId(),
          title: typeof item.title === 'string' ? item.title : 'Cuộc trò chuyện mới',
          createdAt: item.createdAt || new Date().toISOString(),
          updatedAt: item.updatedAt || item.createdAt || new Date().toISOString(),
          messages: Array.isArray(item.messages)
            ? item.messages.filter((message) => message && typeof message.content === 'string')
            : [],
          logs: Array.isArray(item.logs)
            ? item.logs.filter((log) => log && typeof log === 'object').map(normalizeLog)
            : [],
        }))
      if (normalized.length) return normalized
    }
  } catch {
    // Dữ liệu cũ không hợp lệ: khởi tạo lại ở phía client.
  }
  return [createConversation()]
}

export function saveConversations(conversations) {
  try {
    localStorage.setItem(CHATS_KEY, JSON.stringify(conversations))
  } catch (error) {
    console.warn('Không thể lưu lịch sử chat vào localStorage:', error)
  }
}

export function loadActiveConversation() {
  try {
    return localStorage.getItem(ACTIVE_KEY)
  } catch {
    return null
  }
}

export function saveActiveConversation(id) {
  try {
    localStorage.setItem(ACTIVE_KEY, id)
  } catch {
    // Ứng dụng vẫn hoạt động nếu trình duyệt chặn localStorage.
  }
}

export function makeTitle(content) {
  const normalized = content.replace(/\s+/g, ' ').trim()
  return normalized.length > 42 ? `${normalized.slice(0, 42)}…` : normalized
}
