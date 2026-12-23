import { useEffect, useMemo, useRef, useState } from 'react'
import { CalendarRange, FileClock, Menu, MessageSquareText, PanelLeftOpen } from 'lucide-react'
import Composer from './components/Composer.jsx'
import LogView from './components/LogView.jsx'
import Message from './components/Message.jsx'
import Sidebar from './components/Sidebar.jsx'
import PeriodView from './components/PeriodView.jsx'
import Welcome from './components/Welcome.jsx'
import { getProviders, listDocuments, loadSample, streamChat, createChat, readChat, listChats, deleteChat, renameChat } from './lib/api.js'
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
  { id: 'ollama', name: 'Ollama', model: 'Đang kết nối…', available: false, local: true },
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
    try { return localStorage.getItem('ui-datn-provider') || 'ollama' } catch { return 'demo' }
  })
  const [activeView, setActiveView] = useState('chat')
  const [draft, setDraft] = useState('')
  const [sgstr, setSgstr] = useState(true)
  const [focus, setFocus] = useState(null)
  const [loadingSample, setLoadingSample] = useState(false)
  const [streamingId, setStreamingId] = useState(null)
  const [streamingConversationId, setStreamingConversationId] = useState(null)
  const [notice, setNotice] = useState('')
  const abortRef = useRef(null)
  const bottomRef = useRef(null)
  const [syncing, setSyncing] = useState(false)

  useEffect(() => {
    let cancelled = false
    listChats().then(items => {
      if (cancelled) return
      setConversations(current => {
        const remote = items.filter(r => r.message_count && !current.some(c => c.sessionId === r.id))
        return [...current, ...remote.map(r => ({ ...createConversation(), id: r.id, sessionId: r.id,
          title: r.title, updatedAt: r.updated_at, revision: r.revision }))]
      })
    }).catch(error => { if (!cancelled) setNotice(error.message) })
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    let cancelled = false
    const chat = conversations.find(item => item.id === activeId)
    setSyncing(Boolean(chat?.sessionId))
    if (!chat?.sessionId) return
    readChat(chat.sessionId).then(data => {
      if (cancelled) return
      const messages = data.messages.map((m, i) => ({
        ...m, createdAt: m.created_at, citations: m.sources, units: m.retrieval?.units,
        provenance: m.retrieval?.query_provenance, webSources: m.web_sources,
        webSuggestions: m.web_suggestions,
        documentIds: m.document_ids ?? data.messages[i-1]?.document_ids ?? [],
      }))
      updateConversation(activeId, item => ({ ...item, revision: data.revision,
        messages: [...item.messages.slice(0, item.legacyCount || 0), ...messages] }))
      const last = messages.at(-1)
      if (last) {
        setDocuments(current => current.map(doc => ({ ...doc, selected: last.documentIds.includes(doc.document_id) })))
        setSgstr(last.sgstr ?? true)
      }
    }).catch(error => { if (!cancelled) setNotice(error.message) })
      .finally(() => { if (!cancelled) setSyncing(false) })
    return () => { cancelled = true }
  }, [activeId])

  const activeUploads = documents.filter((item) => ['queued', 'processing'].includes(item.status))
    .map((item) => item.document_id).join(',')

  useEffect(() => {
    const controller = new AbortController()
    let timer
    async function syncLibrary() {
      try {
        const records = await listDocuments(controller.signal)
        if (controller.signal.aborted) return
        setDocuments((current) => {
          const saved = new Map(current.map((item) => [item.document_id, item]))
          const updated = records.map((record) => {
            const previous = saved.get(record.document_id)
            saved.delete(record.document_id)
            const selected = previous?.status === 'ready' ? previous.selected : true
            return { ...record, selected: record.status === 'ready' && selected }
          })
          // Older uploads may only have a reference in browser storage.
          return [...updated, ...saved.values()]
        })
        if (activeUploads) timer = setTimeout(syncLibrary, 2000)
      } catch {
        if (!controller.signal.aborted) timer = setTimeout(syncLibrary, 5000)
      }
    }
    syncLibrary()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [activeUploads])

  const activeConversation = conversations.find((item) => item.id === activeId) || conversations[0]
  const selectedProvider = providers.find((item) => (item.optionKey || item.id) === providerId) || providers[0]
  const documentIds = documents.filter((item) => item.status === 'ready' && item.selected).map((item) => item.document_id)

  const explore = (source = null) => {
    setFocus(source)
    setActiveView('sgstr')
  }

  const openSample = async () => {
    setLoadingSample(true)
    setNotice('')
    try {
      const sample = await loadSample()
      setDocuments((current) => [
        { ...sample, selected: true },
        ...current.filter((item) => item.document_id !== sample.document_id),
      ])
      setFocus(sample)
      setActiveView((view) => view === 'log' ? view : 'sgstr')
    } catch (error) {
      setNotice(error.message)
    } finally {
      setLoadingSample(false)
    }
  }

  const prepareQuestion = (id, question) => {
    setDocuments((current) => current.map((item) => ({ ...item, selected: item.document_id === id })))
    setDraft(question)
    setActiveView('chat')
  }

  const lastHistoryWrite = useRef(0)
  useEffect(() => {
    const now = Date.now()
    if (streamingId && now - lastHistoryWrite.current < 1000) return
    saveConversations(conversations)
    lastHistoryWrite.current = now
  }, [conversations, streamingId])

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
    bottomRef.current?.scrollIntoView({ behavior: streamingId ? 'instant' : 'smooth' })
  }, [activeConversation?.messages, streamingId, activeView])

  useEffect(() => {
    getProviders().then((providers) => {
      const items = providers.flatMap((provider) => {
        if (provider.id !== 'ollama') return [provider]
        const options = [{ ...provider, name: 'Ollama' }]
        for (const model of provider.models || []) {
          if (model !== provider.model) {
            options.push({ ...provider, name: 'Ollama', model, available: true, optionKey: `ollama/${model}` })
          }
        }
        return options
      })
      setProviders(items)
      const current = items.find((item) => (item.optionKey || item.id) === providerId)
      if (!current?.available) {
        const available = items.find((item) => item.available && item.local && item.id !== 'demo')
          || items.find((item) => item.id === 'demo')
        setProviderId(available?.optionKey || available?.id || 'demo')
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
    setDraft('')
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
    setDraft('')
    if (streamingId && id !== activeId) abortRef.current?.abort()
    setActiveId(id)
    setStreamingId(null)
    setStreamingConversationId(null)
    setNotice('')
    setActiveView('chat')
    if (window.innerWidth <= 820) setSidebarOpen(false)
  }

  const renameConversation = async (id, title) => {
    const chat = conversations.find(item => item.id === id)
    try {
      const result = chat.sessionId ? await renameChat(chat.sessionId, title) : null
      updateConversation(id, item => ({ ...item, title, revision: result?.revision }))
    } catch (error) { setNotice(error.message) }
  }

  const deleteConversation = async (id) => {
    if (id === activeId && streamingId) abortRef.current?.abort()
    const chat = conversations.find(item => item.id === id)
    if (chat?.sessionId) {
      try { await deleteChat(chat.sessionId) } catch (error) { setNotice(error.message); return }
    }
    const remaining = conversations.filter((item) => item.id !== id)
    if (id === activeId) {
      const next = remaining[0] || createConversation()
      setActiveId(next.id)
      setConversations(remaining.length ? remaining : [next])
    } else {
      setConversations(remaining)
    }
  }

  const send = async (content, historyOverride = null, compare = null, retryId = null) => {
    if (streamingId || syncing) return

    setNotice('')
    const conversationId = activeId
    const requestId = retryId || newId()
    const assistantId = newId()
    const progressLogId = newId()
    const providerSnapshot = selectedProvider
    const useSgstr = compare ? !compare.sgstr : sgstr
    const selectedIds = compare?.documentIds || documentIds
    const history = historyOverride || activeConversation.messages.filter((message) => !message.error)
    const contextLength = compare?.contextLength ?? history.length
    const scopedHistory = history.slice(0, contextLength)
    const boundary = scopedHistory.findLastIndex((m) => m.role === 'assistant' &&
      (m.documentIds?.length !== selectedIds.length || !selectedIds.every(id => m.documentIds?.includes(id))))
    const userMessage = { id: newId(), role: 'user', content, createdAt: new Date().toISOString() }
    const assistantMessage = {
      id: assistantId, requestId, role: 'assistant', content: '', createdAt: new Date().toISOString(),
      sgstr: selectedIds.length ? useSgstr : null, documentIds: selectedIds,
      contextLength, provider: providerSnapshot.id, model: providerSnapshot.model,
    }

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

    let pendingText = ''
    let frame = null
    const flushText = () => {
      if (frame !== null) cancelAnimationFrame(frame)
      frame = null
      if (!pendingText) return
      const text = pendingText
      pendingText = ''
      const progress = progressFallback()
      updateConversation(conversationId, (conversation) => {
        const logs = conversation.logs || []
        const progressExists = logs.some((log) => log.id === progressLogId)

        return {
          ...conversation,
          updatedAt: new Date().toISOString(),
          messages: conversation.messages.map((message) =>
            message.id === assistantId ? { ...message, content: message.content + text } : message
          ),
          logs: progressExists
            ? logs.map((log) => log.id === progressLogId ? { ...log, ...progress, createdAt: log.createdAt } : log)
            : [...logs, progress],
        }
      })
    }

    try {
      let sessionId = activeConversation.sessionId
      if (!sessionId) {
        const created = await createChat()
        sessionId = created.id
        updateConversation(conversationId, item => ({ ...item, sessionId, revision: created.revision, legacyCount: history.length }))
      }
      await streamChat({
        sessionId, requestId, revision: activeConversation.revision ?? 0,
        messages: [...scopedHistory.slice(boundary + 1).slice(-98), userMessage],
        documentIds: selectedIds,
        sgstr: useSgstr,
        provider: providerSnapshot.id,
        model: providerSnapshot.model,
        signal: controller.signal,
        onEvent: (event) => {
          if (event.type === 'meta') {
            appendConversationLog(conversationId, createLog({
              requestId,
              stage: 'model',
              title: 'Mô hình xử lý yêu cầu',
              detail: `Đã chọn ${event.provider}. Một số câu hỏi được trả lời trực tiếp bằng số liệu đã xác nhận.`,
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

          if (event.type === 'retrieval') {
            updateConversation(conversationId, (conversation) => ({
              ...conversation,
              messages: conversation.messages.map((message) => message.id === assistantId
                ? { ...message, units: event.units, provenance: event.query_provenance } : message),
            }))
          }
          if (event.type === 'web_sources') {
            updateConversation(conversationId, (conversation) => ({
              ...conversation,
              messages: conversation.messages.map((message) => message.id === assistantId
                ? { ...message, webSources: event.items, webSuggestions: event.suggestions } : message),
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
            pendingText += event.content
            if (chunkCount === 1) flushText()
            else if (frame === null) frame = requestAnimationFrame(flushText)
          }

          if (event.type === 'done') {
            updateConversation(conversationId, item => ({ ...item, revision: event.revision }))
            flushText()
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

      if (!receivedDone) throw new Error('Kết nối bị ngắt khi đang nhận câu trả lời.')
    } catch (error) {
      flushText()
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
          if (wasAborted) return { ...message, interrupted: true, content: message.content || '*Đã dừng tạo câu trả lời.*' }
          if (!wasAborted) return { ...message, error: true, content: message.content || `Không thể tạo câu trả lời. ${error.message}` }
          return message
        }),
      }))
    } finally {
      if (abortRef.current === controller) {
        setStreamingId(null)
        setStreamingConversationId(null)
        abortRef.current = null
      }
    }
  }

  const retry = (assistantId) => {
    const index = activeConversation.messages.findIndex((message) => message.id === assistantId)
    const before = activeConversation.messages.slice(0, index)
    const lastUserIndex = before.map((message) => message.role).lastIndexOf('user')
    if (lastUserIndex < 0) return
    const prompt = before[lastUserIndex].content
    const reply = activeConversation.messages[index]
    if ((reply.error || reply.interrupted) && index === activeConversation.messages.length - 1) {
      send(prompt, before.slice(0, lastUserIndex), null, reply.requestId)
    } else {
      send(prompt)
    }
  }

  const comparisonAction = (message, index) => {
    const question = activeConversation.messages[index - 1]
    if (message.error || streamingId || question?.role !== 'user' || !message.documentIds?.length) return null
    if (message.provider !== selectedProvider.id || message.model !== selectedProvider.model) return null
    if (message.documentIds.length !== documentIds.length || !message.documentIds.every((id) => documentIds.includes(id))) return null
    return () => send(question.content, null, message)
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
        onRename={renameConversation}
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
            <button className={activeView === 'sgstr' ? 'active' : ''} onClick={() => setActiveView('sgstr')} aria-pressed={activeView === 'sgstr'}>
              <CalendarRange size={16} />
              <span>SG-STR</span>
            </button>
            <button className={activeView === 'log' ? 'active' : ''} onClick={() => setActiveView('log')} aria-pressed={activeView === 'log'}>
              <FileClock size={16} />
              <span>Log</span>
            </button>
          </nav>
        </header>

        <div key={activeView} className={`chat-scroll showing-${activeView}`}>
          {notice && <div className="connection-notice" role="status">{notice}</div>}
          {loadingSample && <div className="connection-notice" role="status">Đang lập chỉ mục FPT. Lần đầu chạy OCR có thể mất vài phút.</div>}
          {activeView === 'sgstr' ? (
            <PeriodView documents={documents} focus={focus} setFocus={setFocus}
              onAsk={prepareQuestion} onSample={openSample} loading={loadingSample}
              busy={Boolean(streamingId)} onUpload={() => setSidebarOpen(true)} />
          ) : activeView === 'chat' ? (
            <>
              {!activeConversation.messages.length ? (
                <Welcome hasPdf={documentIds.length > 0} onExplore={() => explore()}
                  onSample={openSample} loading={loadingSample} />
              ) : (
                <div className="messages">
                  {activeConversation.messages.map((message, index) => (
                    <Message
                      key={message.id}
                      message={message}
                      onExplore={explore}
                      onCompare={comparisonAction(message, index)}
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

        {activeView !== 'sgstr' && <Composer
          value={draft}
          setValue={setDraft}
          sgstr={sgstr}
          onSgstrChange={setSgstr}
          disabled={syncing || !selectedProvider?.available}
          isStreaming={Boolean(streamingId)}
          onSend={send}
          onStop={() => abortRef.current?.abort()}
          providers={providers}
          providerId={providerId}
          selectedProvider={selectedProvider}
          documentCount={documentIds.length}
          onProviderChange={setProviderId}
        />}
      </main>
    </div>
  )
}
