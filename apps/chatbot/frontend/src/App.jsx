import { useEffect, useMemo, useRef, useState } from 'react'
import { FileClock, Menu, MessageSquareText, PanelLeftOpen } from 'lucide-react'
import Composer from './components/Composer.jsx'
import LogView from './components/LogView.jsx'
import Message from './components/Message.jsx'
import Sidebar from './components/Sidebar.jsx'
import Welcome from './components/Welcome.jsx'
import { getProviders, streamChat } from './lib/api.js'
import {
  createConversation,
  loadActiveConversation,
  loadConversations,
  loadDocuments,
  makeTitle,
  newId,
  saveActiveConversation,
  saveConversations,
  saveDocuments,
} from './lib/storage.js'

const fallbackProviders = [
  { id: 'ollama', name: 'Local llm (Ollama)', model: 'gemma3:4b', available: true, local: true },
  { id: 'demo', name: 'Demo', model: 'demo', available: true, local: true },
]

const createLog = ({ requestId, stage, type = 'info', title, detail, source, createdAt }) => ({
  id: newId(),
  requestId,
  stage,
  type,
  title,
  detail,
  source,
  createdAt: createdAt || new Date().toISOString(),
})

export default function App() {
  const initialChats = useMemo(loadConversations, [])
  const [conversations, setConversations] = useState(initialChats)
  const [documents, setDocuments] = useState(loadDocuments)
  const [activeId, setActiveId] = useState(() => {
    const saved = loadActiveConversation()
    return initialChats.some((item) => item.id === saved) ? saved : initialChats[0].id
  })
  const [sidebarOpen, setSidebarOpen] = useState(() => window.innerWidth > 820)
  const [providers, setProviders] = useState(fallbackProviders)
  const [providerId, setProviderId] = useState(() => {
    try { return localStorage.getItem('ui-datn-provider') || 'demo' } catch { return 'demo' }
  })
  const [activeView, setActiveView] = useState('chat')
  const [streamingId, setStreamingId] = useState(null)
  const [streamingConversationId, setStreamingConversationId] = useState(null)
  const [notice, setNotice] = useState('')
  const abortRef = useRef(null)
  const bottomRef = useRef(null)

  const activeConversation = conversations.find((item) => item.id === activeId) || conversations[0]
  const selectedProvider = providers.find((item) => item.id === providerId) || providers[0]
  const documentIds = documents.filter((item) => item.status === 'ready' && item.selected).map((item) => item.document_id)

  useEffect(() => {
    saveConversations(conversations)
  }, [conversations])

  useEffect(() => {
    saveDocuments(documents)
  }, [documents])

  useEffect(() => {
    saveActiveConversation(activeId)
  }, [activeId])

  useEffect(() => {
    try { localStorage.setItem('ui-datn-provider', providerId) } catch { /* Tiếp tục nếu storage bị chặn. */ }
  }, [providerId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [activeConversation?.messages, streamingId, activeView])

  useEffect(() => {
    getProviders().then((items) => {
      setProviders(items)
      const current = items.find((item) => item.id === providerId)
      if (!current?.available) {
        const available = items.find((item) => item.available && item.local && item.id !== 'demo')
          || items.find((item) => item.id === 'demo')
        setProviderId(available?.id || 'demo')
        if (current) setNotice(`${current.name} chưa kết nối. Đã chuyển sang chế độ ${available?.name || 'Demo'}.`)
      }
    }).catch(() => setNotice('Chưa kết nối được backend. Hãy khởi động API tại cổng 8000.'))
  }, [])

  const updateConversation = (id, updater) => {
    setConversations((current) => current.map((item) => item.id === id ? updater(item) : item))
  }

  const appendConversationLog = (conversationId, log) => {
    updateConversation(conversationId, (conversation) => ({
      ...conversation,
      logs: [...(conversation.logs || []), log],
    }))
  }

  const upsertConversationLog = (conversationId, logId, updater, fallback) => {
    updateConversation(conversationId, (conversation) => {
      const logs = conversation.logs || []
      const exists = logs.some((log) => log.id === logId)
      return {
        ...conversation,
        logs: exists
          ? logs.map((log) => log.id === logId ? updater(log) : log)
          : [...logs, fallback],
      }
    })
  }

  const stopCurrentStream = () => {
    if (streamingId) abortRef.current?.abort()
  }

  const newChat = () => {
    stopCurrentStream()
    const conversation = createConversation()
    setConversations((current) => [conversation, ...current])
    setActiveId(conversation.id)
    setStreamingId(null)
    setStreamingConversationId(null)
    setNotice('')
    setActiveView('chat')
    if (window.innerWidth <= 820) setSidebarOpen(false)
  }

  const selectConversation = (id) => {
    if (streamingId && id !== activeId) abortRef.current?.abort()
    setActiveId(id)
    setStreamingId(null)
    setStreamingConversationId(null)
    setNotice('')
    setActiveView('chat')
    if (window.innerWidth <= 820) setSidebarOpen(false)
  }

  const deleteConversation = (id) => {
    if (id === activeId && streamingId) abortRef.current?.abort()
    const remaining = conversations.filter((item) => item.id !== id)
    if (id === activeId) {
      const next = remaining[0] || createConversation()
      setActiveId(next.id)
      setConversations(remaining.length ? remaining : [next])
    } else {
      setConversations(remaining)
    }
  }

  const send = async (content, historyOverride = null) => {
    if (streamingId) return

    setNotice('')
    const conversationId = activeId
    const requestId = newId()
    const assistantId = newId()
    const progressLogId = newId()
    const providerSnapshot = selectedProvider
    const history = historyOverride || activeConversation.messages.filter((message) => !message.error)
    const userMessage = { id: newId(), role: 'user', content, createdAt: new Date().toISOString() }
    const assistantMessage = { id: assistantId, role: 'assistant', content: '', createdAt: new Date().toISOString() }

    updateConversation(conversationId, (conversation) => ({
      ...conversation,
      title: conversation.messages.length ? conversation.title : makeTitle(content),
      messages: [...history, userMessage, assistantMessage],
      logs: [...(conversation.logs || []), createLog({
        requestId,
        stage: 'user_query',
        title: 'Câu hỏi của người dùng',
        detail: content,
        source: 'Người dùng',
      })],
      updatedAt: new Date().toISOString(),
    }))

    setStreamingId(assistantId)
    setStreamingConversationId(conversationId)
    const controller = new AbortController()
    abortRef.current = controller
    let chunkCount = 0
    let characterCount = 0
    let receivedDone = false

    const progressFallback = () => ({
      id: progressLogId,
      requestId,
      stage: 'generation',
      type: 'streaming',
      title: 'Đang tạo câu trả lời',
      detail: `Đã nhận ${chunkCount} phần dữ liệu · ${characterCount} ký tự.`,
      source: `${providerSnapshot?.name || 'AI'} · ${providerSnapshot?.model || 'chưa xác định'}`,
      createdAt: new Date().toISOString(),
    })

    try {
      await streamChat({
        messages: [...history, userMessage],
        documentIds,
        provider: providerSnapshot.id,
        model: providerSnapshot.model,
        signal: controller.signal,
        onEvent: (event) => {
          if (event.type === 'meta') {
            appendConversationLog(conversationId, createLog({
              requestId,
              stage: 'model',
              title: 'Mô hình xử lý yêu cầu',
              detail: `Đã kết nối tới ${event.provider} và bắt đầu phiên sinh câu trả lời.`,
              source: `${event.provider} · ${event.model}`,
            }))
          }

          if (event.type === 'trace') {
            appendConversationLog(conversationId, createLog({
              requestId,
              stage: event.stage || 'trace',
              type: event.status === 'complete' ? 'success' : 'info',
              title: event.title || 'Bước xử lý',
              detail: event.detail || '',
              source: event.source || 'Backend',
            }))
          }

          if (event.type === 'citations') {
            updateConversation(conversationId, (conversation) => ({
              ...conversation,
              messages: conversation.messages.map((message) =>
                message.id === assistantId ? { ...message, citations: event.items } : message),
            }))
          }

          if (event.type === 'chunk') {
            chunkCount += 1
            characterCount += event.content.length
            updateConversation(conversationId, (conversation) => {
              const logs = conversation.logs || []
              const progressExists = logs.some((log) => log.id === progressLogId)
              const progress = progressFallback()

              return {
                ...conversation,
                updatedAt: new Date().toISOString(),
                messages: conversation.messages.map((message) =>
                  message.id === assistantId ? { ...message, content: message.content + event.content } : message
                ),
                logs: progressExists
                  ? logs.map((log) => log.id === progressLogId ? { ...log, ...progress, createdAt: log.createdAt } : log)
                  : [...logs, progress],
              }
            })
          }

          if (event.type === 'done') {
            receivedDone = true
            const finalChunks = event.chunk_count ?? chunkCount
            const finalCharacters = event.character_count ?? characterCount
            upsertConversationLog(
              conversationId,
              progressLogId,
              (log) => ({
                ...log,
                type: 'success',
                title: 'Đã tạo xong câu trả lời',
                detail: `Hoàn tất ${finalChunks} phần dữ liệu · ${finalCharacters} ký tự.`,
              }),
              {
                ...progressFallback(),
                type: 'success',
                title: 'Đã tạo xong câu trả lời',
                detail: `Hoàn tất ${finalChunks} phần dữ liệu · ${finalCharacters} ký tự.`,
              },
            )
          }

          if (event.type === 'error') throw new Error(event.message)
        },
      })

      if (!receivedDone) {
        upsertConversationLog(
          conversationId,
          progressLogId,
          (log) => ({ ...log, type: 'success', title: 'Đã tạo xong câu trả lời' }),
          { ...progressFallback(), type: 'success', title: 'Đã tạo xong câu trả lời' },
        )
      }
    } catch (error) {
      const wasAborted = error.name === 'AbortError'
      upsertConversationLog(
        conversationId,
        progressLogId,
        (log) => ({
          ...log,
          type: wasAborted ? 'warning' : 'error',
          title: wasAborted ? 'Đã dừng tạo câu trả lời' : 'Không thể tạo câu trả lời',
          detail: wasAborted ? 'Yêu cầu bị dừng trước khi hoàn tất.' : (error.message || 'Đã xảy ra lỗi không xác định.'),
        }),
        {
          ...progressFallback(),
          type: wasAborted ? 'warning' : 'error',
          title: wasAborted ? 'Đã dừng tạo câu trả lời' : 'Không thể tạo câu trả lời',
          detail: wasAborted ? 'Yêu cầu bị dừng trước khi hoàn tất.' : (error.message || 'Đã xảy ra lỗi không xác định.'),
        },
      )

      updateConversation(conversationId, (conversation) => ({
        ...conversation,
        messages: conversation.messages.map((message) => {
          if (message.id !== assistantId) return message
          if (wasAborted && !message.content) return { ...message, content: '*Đã dừng tạo câu trả lời.*' }
          if (!wasAborted) return { ...message, error: true, content: message.content || `Không thể tạo câu trả lời. ${error.message}` }
          return message
        }),
      }))
    } finally {
      setStreamingId(null)
      setStreamingConversationId(null)
      abortRef.current = null
    }
  }

  const retry = (assistantId) => {
    const index = activeConversation.messages.findIndex((message) => message.id === assistantId)
    const before = activeConversation.messages.slice(0, index)
    const lastUserIndex = before.map((message) => message.role).lastIndexOf('user')
    if (lastUserIndex < 0) return
    const prompt = before[lastUserIndex].content
    const history = before.slice(0, lastUserIndex)
    send(prompt, history)
  }

  return (
    <div className="app-shell">
      <Sidebar
        conversations={conversations}
        documents={documents}
        setDocuments={setDocuments}
        activeId={activeId}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onSelect={selectConversation}
        onNew={newChat}
        onRename={(id, title) => updateConversation(id, (conversation) => ({ ...conversation, title }))}
        onDelete={deleteConversation}
      />

      <main className={`chat-panel ${sidebarOpen ? 'sidebar-visible' : ''}`}>
        <header className="chat-header">
          <div className="chat-header-start">
            <button className="icon-button sidebar-toggle" onClick={() => setSidebarOpen(true)} aria-label="Mở thanh bên">
              {sidebarOpen ? <Menu size={20} /> : <PanelLeftOpen size={20} />}
            </button>
            <div className="mobile-brand"><span>CHAT A.I+</span></div>
          </div>
          <nav className="view-navigation" aria-label="Chuyển nội dung chính">
            <button className={activeView === 'chat' ? 'active' : ''} onClick={() => setActiveView('chat')} aria-pressed={activeView === 'chat'}>
              <MessageSquareText size={16} />
              <span>Chat</span>
            </button>
            <button className={activeView === 'log' ? 'active' : ''} onClick={() => setActiveView('log')} aria-pressed={activeView === 'log'}>
              <FileClock size={16} />
              <span>Log</span>
            </button>
          </nav>
        </header>

        <div className={`chat-scroll ${activeView === 'log' ? 'showing-log' : 'showing-chat'}`}>
          {activeView === 'chat' ? (
            <>
              {notice && <div className="connection-notice">{notice}</div>}
              {!activeConversation.messages.length ? (
                <Welcome />
              ) : (
                <div className="messages">
                  {activeConversation.messages.map((message) => (
                    <Message
                      key={message.id}
                      message={message}
                      streaming={message.id === streamingId}
                      onRetry={message.role === 'assistant' ? () => retry(message.id) : null}
                    />
                  ))}
                  <div ref={bottomRef} />
                </div>
              )}
            </>
          ) : (
            <LogView
              logs={activeConversation.logs || []}
              isStreaming={streamingConversationId === activeConversation.id}
            />
          )}
        </div>

        <Composer
          disabled={!selectedProvider?.available}
          isStreaming={Boolean(streamingId)}
          onSend={send}
          onStop={() => abortRef.current?.abort()}
          providers={providers}
          providerId={providerId}
          selectedProvider={selectedProvider}
          documentCount={documentIds.length}
          onProviderChange={setProviderId}
        />
      </main>
    </div>
  )
}
