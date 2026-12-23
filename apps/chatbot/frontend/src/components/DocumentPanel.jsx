import { useRef, useState } from 'react'
import { FileText, LoaderCircle, Trash2, UploadCloud, X } from 'lucide-react'
import { removeDocument, uploadDocument } from '../lib/api.js'

const ALLOWED_EXTENSIONS = new Set(['pdf', 'docx', 'txt'])
const PDF_LIMIT_MB = 50
const OTHER_FILE_LIMIT_MB = 10
const statusLabels = {
  queued: 'Đã tải lên · Chờ xử lý',
  processing: 'Đang xử lý PDF…',
  failed: 'Xử lý thất bại · Chọn lại tệp để thử lại',
  pending: 'Chưa lập chỉ mục',
}

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function DocumentPanel({ documents, setDocuments }) {
  const [pendingFiles, setPendingFiles] = useState([])
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef(null)
  const uploading = pendingFiles.length > 0

  async function remove(id) {
    try {
      await removeDocument(id)
      setDocuments((current) => current.filter((item) => item.document_id !== id))
    } catch (error) {
      setError(error.message)
    }
  }

  const validateFiles = (files) => {
    for (const file of files) {
      const extension = file.name.split('.').pop()?.toLowerCase()
      if (!ALLOWED_EXTENSIONS.has(extension)) {
        throw new Error(`“${file.name}” không thuộc định dạng PDF, DOCX hoặc TXT`)
      }
      const maxSizeMb = extension === 'pdf' ? PDF_LIMIT_MB : OTHER_FILE_LIMIT_MB
      if (file.size > maxSizeMb * 1024 * 1024) {
        throw new Error(`“${file.name}” vượt quá dung lượng tối đa ${maxSizeMb} MB`)
      }
      if (!file.size) throw new Error(`“${file.name}” là file rỗng`)
    }
  }

  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || [])
    if (!files.length || uploading) return

    setError('')
    try {
      validateFiles(files)
      const batch = files.map((file, id) => ({ file, id }))
      setPendingFiles(batch)
      const failures = []
      for (const { file, id } of batch) {
        try {
          const document = await uploadDocument(file)
          setDocuments((current) => [
            { ...document, selected: document.status === 'ready' },
            ...current.filter((item) => item.document_id !== document.document_id),
          ])
        } catch (uploadError) {
          failures.push(`${file.name} — ${uploadError.message || 'Không thể tải tài liệu'}`)
          setError(failures.join('\n'))
        } finally {
          setPendingFiles((current) => current.filter((item) => item.id !== id))
        }
      }
    } catch (uploadError) {
      setError(uploadError.message || 'Không thể tải tài liệu')
    } finally {
      setDragging(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  return (
    <section className="document-panel">
      <div className="document-panel-header">
        <div>
          <span>Tài liệu</span>
          <small>{documents.length}</small>
        </div>
        {error && <button onClick={() => setError('')} aria-label="Đóng thông báo"><X size={14} /></button>}
      </div>

      {error && <p className="document-error" title={error}>{error}</p>}

      <button
        type="button"
        className={`document-dropzone ${dragging ? 'dragging' : ''}`}
        onClick={() => inputRef.current?.click()}
        onDragEnter={(event) => { event.preventDefault(); setDragging(true) }}
        onDragOver={(event) => event.preventDefault()}
        onDragLeave={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false)
        }}
        onDrop={(event) => {
          event.preventDefault()
          handleFiles(event.dataTransfer.files)
        }}
        disabled={uploading}
      >
        <UploadCloud size={19} />
        <span>Tải tài liệu lên</span>
        <small>PDF tối đa {PDF_LIMIT_MB} MB · DOCX, TXT tối đa {OTHER_FILE_LIMIT_MB} MB</small>
      </button>
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.txt"
        multiple
        hidden
        onChange={(event) => handleFiles(event.target.files)}
      />

      <div className="document-list">
        {pendingFiles.map(({ file, id }, index) => (
          <div className="document-item" key={`pending-${id}`} role="status">
            <div className="document-file-icon"><FileText size={15} /></div>
            <div className="document-info">
              <strong title={file.name}>{file.name}</strong>
              <span>{formatFileSize(file.size)} · {index === 0 ? 'Đang tải lên…' : 'Chờ tải lên'}</span>
            </div>
            {index === 0 && <LoaderCircle className="spin" size={16} aria-hidden="true" />}
          </div>
        ))}
        {documents.map((document) => (
          <div className="document-item" key={document.document_id}>
            <div className={`document-file-icon ${document.file_type}`}><FileText size={15} /></div>
            <div className="document-info">
              <strong title={document.file_name}>{document.file_name}</strong>
              <span>{formatFileSize(document.file_size)} · {document.status === 'ready'
                ? `${document.chunk_count} đoạn · ${document.reconciled_rows || 0} dòng hiệu chỉnh` : statusLabels[document.status]}</span>
            </div>
            {document.status === 'ready' && <input
              type="checkbox"
              checked={Boolean(document.selected)}
              onChange={(event) => {
                const selected = event.target.checked
                setDocuments((current) => current.map((item) =>
                  item.document_id === document.document_id ? { ...item, selected } : item))
              }}
              aria-label={`Dùng ${document.file_name} cho câu hỏi`}
              title="Dùng tài liệu cho câu hỏi"
            />}
            {['queued', 'processing'].includes(document.status) ? (
              <LoaderCircle className="spin" size={16} aria-label={statusLabels[document.status]} />
            ) : <button
              onClick={() => remove(document.document_id)}
              aria-label={`Xóa ${document.file_name}`}
              title="Xóa khỏi danh sách"
            >
              <Trash2 size={14} />
            </button>}
          </div>
        ))}
        {!documents.length && !uploading && <p className="no-documents">Chưa có tài liệu nào</p>}
      </div>
    </section>
  )
}
