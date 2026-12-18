import { useRef, useState } from 'react'
import { FileText, LoaderCircle, Trash2, UploadCloud, X } from 'lucide-react'
import { uploadDocument } from '../lib/api.js'

const ALLOWED_EXTENSIONS = new Set(['pdf', 'docx', 'txt'])
const MAX_FILE_SIZE = 10 * 1024 * 1024

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function DocumentPanel({ documents, setDocuments }) {
  const [uploading, setUploading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  const validateFiles = (files) => {
    for (const file of files) {
      const extension = file.name.split('.').pop()?.toLowerCase()
      if (!ALLOWED_EXTENSIONS.has(extension)) {
        throw new Error(`“${file.name}” không thuộc định dạng PDF, DOCX hoặc TXT`)
      }
      if (file.size > MAX_FILE_SIZE) {
        throw new Error(`“${file.name}” vượt quá dung lượng tối đa 10 MB`)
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
      setUploading(true)
      for (const file of files) {
        const document = await uploadDocument(file)
        setDocuments((current) => [
          { ...document, selected: document.status === 'ready' },
          ...current.filter((item) => item.document_id !== document.document_id),
        ])
      }
    } catch (uploadError) {
      setError(uploadError.message || 'Không thể tải tài liệu')
    } finally {
      setUploading(false)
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
        {uploading ? <LoaderCircle className="spin" size={19} /> : <UploadCloud size={19} />}
        <span>{uploading ? 'Đang xử lý tài liệu…' : 'Tải tài liệu lên'}</span>
        <small>PDF, DOCX, TXT · tối đa 10 MB</small>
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
        {documents.map((document) => (
          <div className="document-item" key={document.document_id}>
            <div className={`document-file-icon ${document.file_type}`}><FileText size={15} /></div>
            <div className="document-info">
              <strong title={document.file_name}>{document.file_name}</strong>
              <span>{formatFileSize(document.file_size)} · {document.status === 'ready'
                ? `${document.chunk_count} đoạn bằng chứng` : 'Chưa lập chỉ mục'}</span>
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
            <button
              onClick={() => setDocuments((current) => current.filter((item) => item.document_id !== document.document_id))}
              aria-label={`Xóa ${document.file_name}`}
              title="Xóa khỏi danh sách"
            >
              <Trash2 size={14} />
            </button>
          </div>
        ))}
        {!documents.length && <p className="no-documents">Chưa có tài liệu nào</p>}
      </div>
    </section>
  )
}
