import { ArrowRight, CalendarRange } from 'lucide-react'

export default function Welcome({ hasPdf, onExplore, onSample, loading }) {
  return (
    <div className="welcome fullstack-welcome">
      <h1>Hỏi đáp báo cáo tài chính</h1>
      <p>{hasPdf ? 'Nhập câu hỏi bên dưới hoặc chọn một dòng trong bảng để đối chiếu kỳ.'
        : 'Tải PDF ở thanh bên hoặc thử với báo cáo của FPT.'}</p>
      <button className="period-action" disabled={loading} onClick={hasPdf ? onExplore : onSample}>
        <CalendarRange size={18}/>
        {loading ? 'Đang chuẩn bị PDF…' : hasPdf ? 'Đối chiếu kỳ với SG-STR' : 'Thử SG-STR với FPT quý II/2026'}
        <ArrowRight size={17}/>
      </button>
    </div>
  )
}
