import { useState } from 'react'
import { Check, Copy, RotateCcw } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { sourcePdfUrl } from '../lib/api.js'

export default function Message({ message, onRetry, streaming }) {
  const [copied, setCopied] = useState(false)

  const copy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1500)
  }

  if (message.role === 'user') {
    return (
      <article className="message user-message">
        <div className="message-avatar user-avatar">U</div>
        <div className="user-bubble">{message.content}</div>
      </article>
    )
  }

  return (
    <article className={`message assistant-message ${message.error ? 'has-error' : ''}`}>
      <div className="message-avatar assistant-avatar">AI</div>
      <div className="assistant-body">
        {message.content ? (
          <div className="markdown-body">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            {streaming && <span className="stream-cursor" />}
          </div>
        ) : (
          <div className="typing-dots" aria-label="AI đang trả lời"><span /><span /><span /></div>
        )}
        {Boolean(message.citations?.length) && (
          <ul className="message-sources" aria-label="Nguồn PDF">
            {message.citations.map((citation) => (
              <li key={citation.chunk_id}><a href={sourcePdfUrl(citation.document_id, citation.page)}
                target="_blank" rel="noreferrer">[{citation.number}] {citation.file_name} · trang {citation.page}</a></li>
            ))}
          </ul>
        )}
        {!streaming && message.content && (
          <div className="message-actions">
            <button onClick={copy} title="Sao chép">
              {copied ? <Check size={15} /> : <Copy size={15} />}
              <span>{copied ? 'Đã chép' : 'Sao chép'}</span>
            </button>
            {onRetry && <button onClick={onRetry} title="Tạo lại"><RotateCcw size={15} /><span>Tạo lại</span></button>}
          </div>
        )}
      </div>
    </article>
  )
}

