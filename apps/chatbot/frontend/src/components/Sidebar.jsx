import { useMemo, useState } from 'react'
import {
  Check,
  Edit3,
  MessageCircle,
  MoreVertical,
  PanelLeftClose,
  Plus,
  Search,
  Settings,
  Trash2,
  X,
} from 'lucide-react'
import DocumentPanel from './DocumentPanel.jsx'

function groupLabel(date) {
  const today = new Date()
  const value = new Date(date)
  const dayDiff = Math.floor((today.setHours(0, 0, 0, 0) - value.setHours(0, 0, 0, 0)) / 86400000)
  if (dayDiff === 0) return 'Hôm nay'
  if (dayDiff === 1) return 'Hôm qua'
  if (dayDiff < 7) return '7 ngày trước'
  return 'Trước đó'
}

export default function Sidebar({
  conversations,
  documents,
  setDocuments,
  activeId,
  open,
  onClose,
  onSelect,
  onNew,
  onRename,
  onDelete,
}) {
  const [query, setQuery] = useState('')
  const [menuId, setMenuId] = useState(null)
  const [editingId, setEditingId] = useState(null)
  const [draftTitle, setDraftTitle] = useState('')

  const groups = useMemo(() => {
    const filtered = conversations
      .filter((conversation) => conversation.messages.length > 0 || conversation.sessionId)
      .filter((conversation) => conversation.title.toLocaleLowerCase('vi').includes(query.toLocaleLowerCase('vi')))
      .sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
    return filtered.reduce((result, conversation) => {
      const label = groupLabel(conversation.updatedAt)
      result[label] ||= []
      result[label].push(conversation)
      return result
    }, {})
  }, [conversations, query])

  const startRename = (conversation) => {
    setEditingId(conversation.id)
    setDraftTitle(conversation.title)
    setMenuId(null)
  }

  const saveRename = () => {
    if (draftTitle.trim()) onRename(editingId, draftTitle.trim())
    setEditingId(null)
  }

  return (
    <>
      <div className={`mobile-scrim ${open ? 'visible' : ''}`} onClick={onClose} />
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="brand-row">
          <span>CHAT A.I+</span>
          <button className="icon-button collapse-button" onClick={onClose} aria-label="Đóng thanh bên">
            <PanelLeftClose size={19} />
          </button>
        </div>

        <button className="new-chat-button" onClick={onNew}>
          <Plus size={18} />
          <span>Cuộc chat mới</span>
        </button>

        <label className="search-box">
          <Search size={17} />
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Tìm kiếm cuộc trò chuyện" />
          {query && <button onClick={() => setQuery('')} aria-label="Xóa tìm kiếm"><X size={15} /></button>}
        </label>

        <div className="conversation-list">
          {Object.entries(groups).map(([label, items]) => (
            <section className="conversation-group" key={label}>
              <h2>{label}</h2>
              {items.map((conversation) => (
                <div
                  className={`conversation-row ${conversation.id === activeId ? 'active' : ''}`}
                  key={conversation.id}
                >
                  {editingId === conversation.id ? (
                    <form className="rename-form" onSubmit={(event) => { event.preventDefault(); saveRename() }}>
                      <input autoFocus value={draftTitle} onChange={(event) => setDraftTitle(event.target.value)} />
                      <button type="submit" aria-label="Lưu"><Check size={15} /></button>
                    </form>
                  ) : (
                    <button className="conversation-main" onClick={() => onSelect(conversation.id)}>
                      <MessageCircle size={17} />
                      <span>{conversation.title}</span>
                    </button>
                  )}
                  {editingId !== conversation.id && (
                    <button
                      className="conversation-menu-button"
                      onClick={() => setMenuId(menuId === conversation.id ? null : conversation.id)}
                      aria-label="Tùy chọn"
                    >
                      <MoreVertical size={17} />
                    </button>
                  )}
                  {menuId === conversation.id && (
                    <div className="conversation-menu">
                      <button onClick={() => startRename(conversation)}><Edit3 size={15} />Đổi tên</button>
                      <button className="danger" onClick={() => { onDelete(conversation.id); setMenuId(null) }}>
                        <Trash2 size={15} />Xóa
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </section>
          ))}
          {!Object.keys(groups).length && (
            <p className="empty-history">{query ? 'Không tìm thấy cuộc trò chuyện' : 'Lịch sử trò chuyện sẽ xuất hiện tại đây'}</p>
          )}
        </div>

        <DocumentPanel documents={documents} setDocuments={setDocuments} />

        <div className="sidebar-footer">
          <button className="sidebar-settings" type="button">
            <Settings size={20} />
            <span>Settings</span>
          </button>
          <div className="sidebar-user">
            <div className="avatar">U</div>
            <div><strong>User</strong><span>Người dùng cục bộ</span></div>
          </div>
        </div>
      </aside>
    </>
  )
}

