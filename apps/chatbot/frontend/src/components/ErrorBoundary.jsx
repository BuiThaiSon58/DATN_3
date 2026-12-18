import { Component } from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('UI runtime error:', error, info)
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <main className="error-screen">
        <div className="error-card">
          <div className="error-icon"><AlertTriangle size={25} /></div>
          <h1>Giao diện gặp sự cố</h1>
          <p>Nội dung trò chuyện vẫn được lưu trên trình duyệt. Bạn có thể tải lại để tiếp tục.</p>
          <button onClick={() => window.location.reload()}><RefreshCw size={17} />Tải lại giao diện</button>
          <details><summary>Chi tiết kỹ thuật</summary><code>{this.state.error.message}</code></details>
        </div>
      </main>
    )
  }
}
