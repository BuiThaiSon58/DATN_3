from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = OUT / "SGSTR_Tong_quan_phuong_phap_18-11-2026.pptx"
WORKFLOW = OUT / "assets/sgstr_workflow.png"
TARGET = OUT / "SGSTR_Tom_tat_4_slide_18-11-2026.pptx"

NAVY = RGBColor(23, 45, 84)
TEAL = RGBColor(13, 143, 136)
PALE = RGBColor(242, 246, 250)
LIGHT = RGBColor(225, 246, 243)
MID = RGBColor(93, 109, 126)
RED = RGBColor(183, 54, 54)
WHITE = RGBColor(255, 255, 255)
BLACK = RGBColor(30, 36, 42)
GOLD = RGBColor(155, 107, 20)
FONT = "Aptos"


def clear(prs):
    for sid in list(prs.slides._sldIdLst):
        prs.part.drop_rel(sid.rId)
        prs.slides._sldIdLst.remove(sid)


def box(slide, x, y, w, h, fill=None, line=None, radius=False):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line; sh.line.width = Pt(1)
    return sh


def text(slide, value, x, y, w, h, size=14, color=BLACK, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, fill=None, line=None, radius=False):
    sh = box(slide, x, y, w, h, fill, line, radius)
    tf = sh.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(.06)
    tf.margin_top = tf.margin_bottom = Inches(.04)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = value; r.font.name = FONT; r.font.size = Pt(size)
    r.font.bold = bold; r.font.color.rgb = color
    return sh


def bullets(slide, items, x, y, w, h, size=14):
    sh = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = sh.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(.02)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + item; p.space_after = Pt(6); p.line_spacing = 1.05
        p.font.name = FONT; p.font.size = Pt(size); p.font.color.rgb = BLACK
    return sh


def header(slide, title, section, page):
    text(slide, section.upper(), .55, .18, 3.4, .24, 9, TEAL, True)
    text(slide, title, .55, .47, 11.9, .5, 24, NAVY, True)
    box(slide, .55, 1.02, 12.2, .025, TEAL)
    text(slide, str(page), 12.35, 7.12, .35, .18, 8, MID, align=PP_ALIGN.RIGHT)


def related_table(slide):
    data = [
        ("Công trình", "Hướng nghiên cứu", "Khoảng trống so với SG-STR"),
        ("HiTab; TRH2TQA", "Hiểu bảng phân cấp và quan hệ header–ô dữ liệu.", "Không chuyên xác minh temporal provenance đã trích xuất."),
        ("FINSTRUCT", "Khôi phục cấu trúc logic tài chính bằng parsing và LLM.", "Không trực tiếp giải typed temporal reconciliation từ PDF."),
        ("MRAG", "Truy hồi và xếp hạng theo nội dung và thời gian.", "Chọn bằng chứng, không kiểm chứng kỳ của từng giá trị bảng."),
        ("SelectiveNet", "Cho phép từ chối khi dự đoán không đủ tin cậy.", "Không kiểm chứng kỳ dựa trên cấu trúc và PDF nguồn."),
    ]
    table = slide.shapes.add_table(5, 3, Inches(.62), Inches(1.28), Inches(12.05), Inches(4.8)).table
    table.columns[0].width = Inches(2.25); table.columns[1].width = Inches(4.25); table.columns[2].width = Inches(5.55)
    for r in range(5):
        for c in range(3):
            cell = table.cell(r, c); cell.text = data[r][c]
            cell.margin_left = cell.margin_right = Inches(.07)
            cell.margin_top = cell.margin_bottom = Inches(.05)
            cell.fill.solid(); cell.fill.fore_color.rgb = NAVY if r == 0 else (LIGHT if r % 2 else WHITE)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if r == 0 else PP_ALIGN.LEFT
                for run in p.runs:
                    run.font.name = FONT; run.font.size = Pt(12 if r == 0 else 11.5)
                    run.font.bold = r == 0 or c == 0; run.font.color.rgb = WHITE if r == 0 else BLACK
    text(slide, "Khoảng trống: chưa tập trung trực tiếp vào đối chiếu PDF để xác minh và hiệu chỉnh có chọn lọc kỳ của từng giá trị đã truy xuất.",
         .82, 6.25, 11.55, .52, 12, TEAL, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, TEAL, True)


prs = Presentation(SOURCE); clear(prs)

# Slide 1
s = prs.slides.add_slide(prs.slide_layouts[6]); header(s, "Vấn đề: đúng nội dung nhưng sai kỳ thời gian", "SG-STR", 1)
bullets(s, [
    "Financial QA cần đồng thời đúng chỉ tiêu, giá trị và kỳ thời gian.",
    "Bảng nhiều tầng và OCR có thể làm mất quan hệ giữa giá trị, cột và header.",
    "Cùng một ngày có thể là thời điểm số dư hoặc endpoint của một khoảng phát sinh.",
    "Temporal provenance sai làm bằng chứng đúng bị lọc bỏ hoặc xếp hạng không phù hợp.",
], .72, 1.35, 6.1, 4.6, 14)
text(s, "Parent: Kỳ 9 tháng kết thúc ngày\nChild: 30/09/2025", 7.15, 1.42, 5.05, .95, 16, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, TEAL, True)
text(s, "Sai khi chỉ đọc ngày\nPOINT_IN_TIME(30/09/2025)", 7.15, 2.75, 5.05, 1.05, 17, RED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, RED, True)
text(s, "Đúng khi khôi phục đủ ngữ cảnh\nRANGE(01/01/2025 → 30/09/2025)", 7.15, 4.15, 5.05, 1.05, 17, TEAL, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, TEAL, True)
text(s, "Bài toán không chỉ là tìm đúng số liệu, mà còn phải xác minh số liệu đó thuộc kỳ nào.", .95, 6.25, 11.45, .48, 13, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, LIGHT, radius=True)

# Slide 2
s = prs.slides.add_slide(prs.slide_layouts[6]); header(s, "Related Work và khoảng trống nghiên cứu", "Related Work", 2); related_table(s)

# Slide 3
s = prs.slides.add_slide(prs.slide_layouts[6]); header(s, "SG-STR: xác minh và hiệu chỉnh có chọn lọc", "Phương pháp", 3)
bullets(s, [
    "E1 định vị đúng dòng và vùng bảng nguồn.",
    "E2 khôi phục Value → Column → Header → Period.",
    "C8/C7 kiểm tra phạm vi header và xung đột ngữ nghĩa.",
    "Chỉ phát hành khi mapping đầy đủ và truy vết được về PDF.",
    "Kết quả: KEEP_VERIFIED, RECONCILE hoặc ABSTAIN.",
], .68, 1.25, 4.25, 5.2, 12.5)
s.shapes.add_picture(str(WORKFLOW), Inches(4.82), Inches(1.35), width=Inches(7.7))
text(s, "Nguyên tắc: không bắt buộc dự đoán cho mọi trường hợp; thiếu bằng chứng thì ABSTAIN.",
     .9, 6.35, 11.45, .42, 12, TEAL, True, PP_ALIGN.CENTER)

# Slide 4
s = prs.slides.add_slide(prs.slide_layouts[6]); header(s, "Kết quả bước đầu, giới hạn và hướng phát triển", "Đánh giá", 4)
text(s, "KẾT QUẢ ADAPTATION/DEV", .7, 1.27, 3.8, .35, 11.5, TEAL, True, PP_ALIGN.CENTER)
for i, (label, value) in enumerate([("Accuracy", "58,15% → 68,17%"), ("Sửa đúng mismatch", "193/806"), ("Wrong publications", "34")]):
    y = 1.82 + i*.88
    text(s, label, .78, y, 2.05, .58, 12.5, NAVY, True, fill=PALE, radius=True)
    text(s, value, 2.98, y, 1.75, .58, 14.5, TEAL if i < 2 else RED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, TEAL if i < 2 else RED, True)
text(s, "Kết quả phát triển, chưa phải đánh giá độc lập cuối cùng.", .82, 4.75, 3.85, .7, 10.5, MID, False, PP_ALIGN.CENTER)

text(s, "GIỚI HẠN", 4.95, 1.27, 3.35, .35, 11.5, GOLD, True, PP_ALIGN.CENTER)
bullets(s, [
    "Rule coverage chưa bao phủ mọi cấu trúc và cách diễn đạt.",
    "OCR/geometry thiếu làm scope không thể xác minh.",
    "ABSTAIN còn cao và safety chưa loại bỏ mọi publication sai.",
], 5.0, 1.82, 3.25, 3.8, 12)

text(s, "HƯỚNG PHÁT TRIỂN", 8.55, 1.27, 3.95, .35, 11.5, NAVY, True, PP_ALIGN.CENTER)
bullets(s, [
    "SLM đề xuất temporal hypothesis linh hoạt hơn.",
    "SG-STR tiếp tục kiểm chứng alignment, scope và C7/C8.",
    "SLM không tự quyết định RECONCILE.",
    "Cần đánh giá trên PDF độc lập.",
], 8.62, 1.82, 3.7, 3.8, 12)
text(s, "Thông điệp: Financial QA cần bằng chứng đúng kỳ, không chỉ đúng nội dung.",
     .92, 6.12, 11.4, .65, 16, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, NAVY, radius=True)

prs.save(TARGET)
print(TARGET)
