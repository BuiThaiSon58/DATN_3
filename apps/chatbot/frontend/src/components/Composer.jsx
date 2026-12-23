import { ChevronDown, Send, Square } from 'lucide-react'
import { useEffect, useRef } from 'react'

export default function Composer({
  disabled,
  isStreaming,
  onSend,
  onStop,
  providers,
  providerId,
  selectedProvider,
  documentCount,
  onProviderChange,
  value,
  setValue,
  sgstr,
  onSgstrChange,
}) {
  const textareaRef = useRef(null)

  useEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) return
    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, 180)}px`
  }, [value])

  const submit = () => {
    const content = value.trim()
    if (!content || disabled || isStreaming) return
    setValue('')
    onSend(content)
  }

  return (
    <div className="composer-wrap">
      <div className="composer">
        <textarea
          ref={textareaRef}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault()
              submit()
            }
          }}
          placeholder={documentCount ? 'Hỏi về báo cáo đã chọn…' : 'Bạn muốn hỏi gì?'}
          rows={1}
          disabled={disabled}
          autoFocus
        />
        <div className="composer-toolbar">
          <div className="composer-tools-left">
            {documentCount > 0 && (
              <label className="period-switch" title="Áp dụng kỳ do SG-STR hiệu chỉnh cho câu hỏi tiếp theo">
                <input type="checkbox" role="switch" checked={sgstr} disabled={isStreaming}
                  onChange={(event) => onSgstrChange(event.target.checked)} />
                SG-STR
              </label>
            )}
          </div>
          <div className="composer-tools-right">
            <label className="composer-model-select">
              <span>
                <strong>{selectedProvider?.name || 'Chọn mô hình'}</strong>
                <small>{selectedProvider?.model || 'Chưa cấu hình'}</small>
              </span>
              <select
                value={providerId}
                onChange={(event) => onProviderChange(event.target.value)}
                disabled={isStreaming}
                aria-label="Chọn mô hình AI"
              >
                {providers.map((provider) => (
                  <option key={provider.optionKey || provider.id} value={provider.optionKey || provider.id} disabled={!provider.available}>
                    {provider.name}{provider.id === 'ollama' ? ` · ${provider.model}` : ''}{provider.available ? '' : ' — chưa cấu hình'}
                  </option>
                ))}
              </select>
              <ChevronDown size={16} />
            </label>
            <span className={`status-dot ${selectedProvider?.available ? 'online' : ''}`} title="Trạng thái cấu hình" />
            {isStreaming ? (
              <button className="send-button stop" onClick={onStop} title="Dừng tạo"><Square size={14} fill="currentColor" /></button>
            ) : (
              <button className="send-button" onClick={submit} disabled={!value.trim() || disabled} title="Gửi">
                <Send size={18} />
              </button>
            )}
          </div>
        </div>
      </div>
      <p className="composer-note">{documentCount
        ? `${documentCount} PDF đã chọn${selectedProvider?.local ? '' : ' · Trích đoạn được gửi đến mô hình đã chọn'}`
        : 'Chọn PDF trong thanh bên để hỏi theo tài liệu.'}</p>
    </div>
  )
}

