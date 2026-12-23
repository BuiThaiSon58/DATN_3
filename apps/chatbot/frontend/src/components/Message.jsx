import { memo, useState } from 'react'
import { ArrowLeftRight, CalendarRange, Check, Copy, RotateCcw } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { sourcePdfUrl } from '../lib/api.js'

const AnswerText = memo(function AnswerText({ content, streaming, webSources }) {
  const linked = webSources?.length ? content.replace(/\[W(\d+)\]/g, (marker, n) => {
    const url = webSources[Number(n) - 1]?.url
    return url?.startsWith('https://') ? `[W${n}](<${url.replace(/[<>\s]/g, encodeURIComponent)}>)` : marker
  }) : content
  return (
    <div className={`markdown-body${streaming ? ' streaming' : ''}`} aria-busy={streaming}>
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{linked}</ReactMarkdown>
    </div>
  )
})

export default function Message({ message, onRetry, streaming, onExplore, onCompare }) {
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
          <AnswerText content={message.content} streaming={streaming} webSources={message.webSources} />
        ) : (
          <div className="typing-dots" role="status">
            {message.documentIds?.length && !message.citations ? 'Đang tìm trong PDF' : 'Đang chuẩn bị câu trả lời'}
            <span /><span /><span />
          </div>
        )}
        {Boolean(message.webSources?.length) && (
          <section className="web-sources">
            <strong>Nguồn web</strong>
            {message.webSources.map((source, i) => (
              <a key={i} href={source.url} target="_blank" rel="noopener noreferrer">
                [W{i + 1}] {source.title}
              </a>
            ))}
            {message.webSuggestions && <iframe title="Gợi ý tìm kiếm Google"
              sandbox="allow-popups allow-popups-to-escape-sandbox" referrerPolicy="no-referrer"
              srcDoc={message.webSuggestions} />}
          </section>
        )}
        {Boolean(message.units?.length) && (
          <details className="source-details">
            <summary>Đã xác nhận {message.units.filter(u => u.status === 'FULL').length}/{message.units.length} mục</summary>
            <ul>{message.units.map(unit => (
              <li key={unit.id}>{unit.label} · {unit.period.date || unit.period.label || [unit.period.start, unit.period.end].join(' – ')} · {
                unit.conflict ? 'Số liệu mâu thuẫn'
                  : unit.source_type === 'USER_PROVIDED' ? 'Bạn cung cấp, chưa xác minh với PDF'
                  : unit.source_type === 'DERIVED' ? 'Tính từ dữ liệu bổ sung'
                  : unit.status === 'FULL' ? 'Đã xác nhận'
                  : unit.location_only ? 'Chỉ gợi ý trang' : 'Thiếu bằng chứng'
              }</li>
            ))}</ul>
          </details>
        )}
        {Boolean(message.citations?.length) && (
          <details className="source-details">
            <summary>{message.citations.length} nguồn PDF</summary>
            <ul className="message-sources" aria-label="Nguồn PDF">
              {message.citations.map((citation) => (
                <li key={citation.chunk_id}>
                  <a href={sourcePdfUrl(citation.document_id, citation.page)} target="_blank" rel="noreferrer">
                    [{citation.number}] {citation.file_name} · trang {citation.page}
                    {citation.location_only ? ' · Chỉ để tra cứu' : ''}
                  </a>
                  {citation.chunk_type === 'table_row' &&
                    <button onClick={() => onExplore(citation)}>Đối chiếu dòng [{citation.number}]</button>}
                  {citation.excerpt && <p>{citation.excerpt}</p>}
                </li>
              ))}
            </ul>
          </details>
        )}
        {typeof message.sgstr === 'boolean' && !streaming && !message.error && (
          <div className="period-actions">
            <strong className={message.sgstr ? '' : 'off'}>SG-STR {message.sgstr ? 'bật' : 'tắt'}</strong>
            {message.citations?.some((item) => item.chunk_type === 'table_row') &&
              <button onClick={() => onExplore(message.citations.find((item) => item.chunk_type === 'table_row'))}>
                <CalendarRange size={15} /> Đối chiếu kỳ
              </button>}
            {onCompare && <button onClick={onCompare}>
              <ArrowLeftRight size={15} /> Hỏi lại với SG-STR {message.sgstr ? 'tắt' : 'bật'}
            </button>}
          </div>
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

