import { useEffect, useState } from 'react'
import { ArrowRight, CalendarRange, ExternalLink, FileText, MessageSquareText, Search } from 'lucide-react'
import { getPeriods, sourcePdfUrl } from '../lib/api.js'

const dateText = (iso) => iso?.split('-').reverse().join('/')
const names = {
  '01-01/12-31': 'Năm ', '01-01/06-30': '6 tháng đầu năm ', '07-01/12-31': '6 tháng cuối năm ',
  '01-01/03-31': 'Quý I/', '04-01/06-30': 'Quý II/', '07-01/09-30': 'Quý III/', '10-01/12-31': 'Quý IV/',
}

function periodTitle(period) {
  if (!period) return 'Chưa xác định'
  if (period.date) return dateText(period.date)
  if (!period.start || !period.end) return period.label || 'Chưa xác định'
  const year = period.start.slice(0, 4)
  const name = names[period.start.slice(5) + '/' + period.end.slice(5)]
  return name && period.end.startsWith(year) ? name + year : 'Khoảng thời gian'
}

function Period({ period }) {
  return (
    <div className="period-dates">
      <strong>{periodTitle(period)}</strong>
      {period?.start && period.end && <small>{dateText(period.start)} – {dateText(period.end)}</small>}
    </div>
  )
}

function statusText(row) {
  if (row.applied) return 'Đã hiệu chỉnh'
  if (row.decision === 'KEEP_VERIFIED') return 'Kỳ trùng khớp'
  return 'Chưa đủ căn cứ'
}

function questionFor(row) {
  const period = (row.columns.find((item) => item.changed) || row.columns[0])?.after
  let when = ''
  if (period?.date) when = ' ngày ' + dateText(period.date)
  else if (period?.start && period.end) {
    const title = periodTitle(period)
    when = title === 'Khoảng thời gian'
      ? ' từ ngày ' + dateText(period.start) + ' đến ngày ' + dateText(period.end)
      : ' ' + title.charAt(0).toLowerCase() + title.slice(1)
  }
  return row.label + when + ' là bao nhiêu?'
}

function Comparison({ doc, row, onAsk, busy }) {
  const question = questionFor(row)
  const changed = row.columns.filter((value) => value.changed).length
  return (
    <section className="period-detail">
      <div className="period-meta">
        <span>{statusText(row)}</span>
        <a href={sourcePdfUrl(doc.document_id, row.page)} target="_blank" rel="noreferrer">
          Mở PDF · trang {row.page} <ExternalLink size={14} />
        </a>
      </div>
      <h2>{row.label}</h2>
      <p>{row.applied
        ? `SG-STR đã đổi kỳ của ${changed}/${row.columns.length} giá trị sau khi đối chiếu tiêu đề cột trên PDF.`
        : row.decision === 'KEEP_VERIFIED'
          ? 'Các kỳ trích xuất khớp với kỳ xác minh trên PDF.'
          : 'SG-STR giữ kỳ trích xuất vì chưa xác minh được đầy đủ các cột.'}</p>
      {row.columns.length > 0 && (
        <div className="period-grid">
          <div className="period-colnames">
            <span>Giá trị {row.unit && '(' + row.unit + ')'}</span>
            <span>Trước · Tắt</span>
            <span>Sau · Bật</span>
          </div>
          {row.columns.map((column) => (
            <div key={column.value_index} className={'period-line' + (column.changed ? ' changed' : '')}>
              <div className="period-amount">
                <small>Cột {column.value_index + 1}</small>
                <strong>{column.raw_value} <span>{row.unit}</span></strong>
              </div>
              <Period period={column.before} />
              <ArrowRight size={16} aria-hidden="true" />
              <Period period={column.after} />
            </div>
          ))}
        </div>
      )}
      <details className="period-audit" open={!row.columns.length}>
        <summary>Trích đoạn và quyết định SG-STR</summary>
        <p>{row.excerpt}</p>
        <code>{[row.decision, row.reason].filter(Boolean).join(' · ')}</code>
      </details>
      <div className="period-question">
        <p>{question}</p>
        <button className="period-action" disabled={busy} onClick={() => onAsk(doc.document_id, question)}>
          <MessageSquareText size={16} /> Hỏi trong Chat
        </button>
        <small>Điền câu hỏi và chỉ chọn PDF này. Bạn có thể sửa trước khi gửi.</small>
      </div>
    </section>
  )
}

function RowBrowser({ doc, focus, setFocus, onAsk, busy }) {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('')
  const [onlyChanged, setOnlyChanged] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    getPeriods(doc.document_id, controller.signal).then(setRows).catch((err) => {
      if (!controller.signal.aborted) setError(err.message)
    })
    return () => controller.abort()
  }, [doc.document_id])
  if (error) return <p role="alert">{error}</p>
  if (!rows) return <p role="status">Đang đọc các dòng bảng…</p>
  if (!rows.length) return <p>PDF này chỉ có các đoạn văn bản. Bạn có thể hỏi trong Chat hoặc chọn báo cáo khác để đối chiếu kỳ.</p>

  const count = rows.filter((row) => row.applied).length
  const visible = rows.filter((row) => (!onlyChanged || row.applied)
    && row.label.toLocaleLowerCase('vi').includes(filter.trim().toLocaleLowerCase('vi')))
  const row = visible.find((item) => item.chunk_id === focus?.chunk_id) || visible[0]
  if (focus?.chunk_id && !rows.some((item) => item.chunk_id === focus.chunk_id)) {
    return <p role="status">Dòng này không còn trong chỉ mục. <button className="sample-link"
      onClick={() => setFocus(null)}>Xem các dòng hiện có</button></p>
  }
  return (
    <div className="period-layout">
      <aside className="period-picker">
        <strong>{count}/{rows.length} dòng được hiệu chỉnh</strong>
        <label className="period-search">
          <Search size={16} />
          <input type="search" aria-label="Tìm chỉ tiêu" placeholder="Tìm chỉ tiêu" value={filter}
            onChange={(event) => setFilter(event.target.value)} />
        </label>
        {count > 0 && <label className="period-filter">
          <input type="checkbox" checked={onlyChanged} onChange={(event) => setOnlyChanged(event.target.checked)} />
          Chỉ xem dòng đã hiệu chỉnh
        </label>}
        <div className="period-list">
          {visible.map((item) => (
            <button key={item.chunk_id} aria-pressed={item === row}
              onClick={() => setFocus({ document_id: doc.document_id, chunk_id: item.chunk_id })}>
              <strong>{item.label}</strong>
              <small>Trang {item.page} · {statusText(item)}</small>
            </button>
          ))}
        </div>
      </aside>
      {row ? <Comparison key={row.chunk_id} doc={doc} row={row} onAsk={onAsk} busy={busy} />
        : <p>Không tìm thấy chỉ tiêu phù hợp.</p>}
    </div>
  )
}

export default function PeriodView({ documents, focus, setFocus, onAsk, onSample, loading, busy, onUpload }) {
  const pdfs = documents.filter((item) => item.status === 'ready')
  const doc = pdfs.find((item) => item.document_id === focus?.document_id)
    || pdfs.find((item) => item.selected) || pdfs[0]
  return (
    <div className="period-view">
      <h1><CalendarRange size={25} /> Đối chiếu kỳ với SG-STR</h1>
      <p>Chọn một dòng để xem cùng giá trị được gắn với kỳ nào trước và sau khi kiểm tra PDF.</p>
      <div className="period-documents">
        {doc ? (
          <label>
            <FileText size={17} />
            <select aria-label="PDF đối chiếu" value={doc.document_id}
              onChange={(event) => setFocus({ document_id: event.target.value })}>
              {pdfs.map((item) => <option key={item.document_id} value={item.document_id}>{item.file_name}</option>)}
            </select>
          </label>
        ) : <button className="period-action" onClick={onUpload}>Chọn PDF ở thanh bên</button>}
        <button className="sample-link" disabled={loading} onClick={onSample}>
          {loading ? 'Đang chuẩn bị PDF…' : 'Dùng mẫu FPT quý II/2026'}
        </button>
      </div>
      {focus?.chunk_id && focus.document_id !== doc?.document_id
        ? <p role="status">Hãy tải lại PDF của nguồn [{focus.number}] để đối chiếu dòng này.
          <button className="sample-link" onClick={() => setFocus(null)}>Xem PDF đang có</button></p>
        : doc && <RowBrowser key={doc.document_id} doc={doc} focus={focus} setFocus={setFocus} onAsk={onAsk} busy={busy} />}
    </div>
  )
}
