import { useEffect, useRef } from 'react'
import { Clock3, Database } from 'lucide-react'

const stageLabels = {
  user_query: 'INPUT',
  extract_query: 'QUERY',
  context: 'CONTEXT',
  model: 'MODEL',
  reasoning_summary: 'PROCESS',
  generation: 'OUTPUT',
  finalize: 'FINAL',
}

const actorForLog = (log) => ['user_query', 'extract_query'].includes(log.stage) ? 'user' : 'assistant'

const formatTime = (value) => new Intl.DateTimeFormat('vi-VN', {
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
}).format(new Date(value))

export default function LogView({ logs, isStreaming }) {
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [logs])

  return (
    <section className="log-view" aria-labelledby="log-view-title">
      <div className="log-view-heading">
        <div className="log-view-icon"><Database size={22} /></div>
        <div className="log-heading-copy">
          <div className="log-heading-title">
            <h1 id="log-view-title">Log cuộc trò chuyện</h1>
            {isStreaming && <span className="log-live"><i />Đang cập nhật</span>}
          </div>
          <p>Query đã trích xuất, các bước xử lý, nguồn và tiến độ tạo câu trả lời.</p>
        </div>
      </div>

      {!logs.length ? (
        <div className="log-empty">
          <Database size={24} />
          <strong>Chưa có log trong cuộc trò chuyện này</strong>
          <span>Hãy gửi một câu hỏi để bắt đầu ghi nhận quá trình xử lý.</span>
        </div>
      ) : (
        <div className="log-list">
          {logs.map((log, index) => {
            const actor = actorForLog(log)
            const isUserLog = actor === 'user'
            const previousActor = index > 0 ? actorForLog(logs[index - 1]) : null
            const showAvatar = actor !== previousActor

            return (
              <article className={`log-message ${isUserLog ? 'log-user-message' : 'log-ai-message'} ${showAvatar ? '' : 'continuation'}`} key={log.id}>
                {showAvatar ? (
                  <div className={`message-avatar ${isUserLog ? 'user-avatar' : 'assistant-avatar'}`}>
                    {isUserLog ? 'U' : 'AI'}
                  </div>
                ) : (
                  <div className="log-avatar-spacer" aria-hidden="true" />
                )}
                <div className={`log-item ${log.type || 'info'}`}>
                  <div className="log-content">
                    <div className="log-item-heading">
                      <div>
                        <span className={`log-stage ${log.type === 'streaming' ? 'streaming' : ''}`}>
                          {stageLabels[log.stage] || 'TRACE'}
                        </span>
                        <strong>{log.title}</strong>
                      </div>
                      <span><Clock3 size={13} />{formatTime(log.createdAt)}</span>
                    </div>
                    <p>{log.detail}</p>
                    <small>Nguồn: {log.source}</small>
                  </div>
                </div>
              </article>
            )
          })}
          <div ref={endRef} />
        </div>
      )}

      <p className="log-disclaimer">
        Log hiển thị trace xử lý và tóm tắt các bước có thể quan sát, không hiển thị suy luận nội bộ nguyên văn của mô hình.
      </p>
    </section>
  )
}
