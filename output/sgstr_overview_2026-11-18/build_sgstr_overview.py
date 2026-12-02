from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
TEMPLATE = ROOT / "output/sgstr_progress_2026-11-17/Bao_cao_tien_do_SGSTR_17-11-2026.pptx"
TARGET = OUT / "SGSTR_Tong_quan_phuong_phap_18-11-2026.pptx"

NAVY = RGBColor(23, 45, 84)
TEAL = RGBColor(13, 143, 136)
PALE = RGBColor(242, 246, 250)
LIGHT_TEAL = RGBColor(225, 246, 243)
MID = RGBColor(93, 109, 126)
RED = RGBColor(183, 54, 54)
WHITE = RGBColor(255, 255, 255)
BLACK = RGBColor(30, 36, 42)
GOLD = RGBColor(155, 107, 20)
FONT = "Aptos"


def clear_slides(prs):
    for sid in list(prs.slides._sldIdLst):
        prs.part.drop_rel(sid.rId)
        prs.slides._sldIdLst.remove(sid)


def rect(slide, x, y, w, h, fill=None, line=None, radius=False):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid(); shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line; shape.line.width = Pt(1)
    return shape


def text(slide, value, x, y, w, h, size=14, color=BLACK, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, fill=None, line=None,
         radius=False, margin=0.05):
    box = rect(slide, x, y, w, h, fill, line, radius)
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = value
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    return box


def bullets(slide, values, x, y, w, h, size=14):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    first = True
    for value in values:
        level, item = value if isinstance(value, tuple) else (0, value)
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.text = ("• " if level == 0 else "– ") + item
        p.level = level; p.space_after = Pt(5 if level == 0 else 3); p.line_spacing = 1.05
        p.font.name = FONT; p.font.size = Pt(size if level == 0 else size-1); p.font.color.rgb = BLACK
    return box


def header(slide, title, section, page):
    text(slide, section.upper(), 0.55, 0.18, 3.2, 0.25, 9, TEAL, True)
    text(slide, title, 0.55, 0.48, 11.9, 0.48, 24, NAVY, True)
    rect(slide, 0.55, 1.02, 12.2, 0.025, TEAL)
    text(slide, str(page), 12.35, 7.12, 0.35, 0.18, 8, MID, align=PP_ALIGN.RIGHT)


def add_slide(prs, title, section, page, items=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    header(slide, title, section, page)
    if items:
        bullets(slide, items, 0.72, 1.30, 11.8, 5.75, 14)
    return slide


def create_workflow():
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(14, 7.4), dpi=180)
    ax.set_xlim(0, 14); ax.set_ylim(0, 7.4); ax.axis("off")
    ax.text(0.5, 6.92, "SG-STR: xác minh và hiệu chỉnh có chọn lọc từ PDF nguồn",
            fontsize=22, weight="bold", color="#172d54")
    ax.text(0.5, 6.52, "Kỳ chỉ được phát hành khi mapping đầy đủ, duy nhất và vượt qua kiểm tra an toàn",
            fontsize=11.5, color="#5d6d7e")

    nodes = [
        (1.2, 4.1, 1.9, 1.25, "Table-row\nCandidate + PDF/OCR", "#172d54"),
        (3.65, 4.1, 1.9, 1.25, "E1\nĐịnh vị dòng nguồn", "#0d8f88"),
        (6.05, 4.1, 2.0, 1.25, "E2\nValue → Column\n→ Header → Period", "#0d8f88"),
        (8.75, 4.1, 2.2, 1.25, "Source validation\nApplicability + C8 + C7\nAtomic completeness", "#9b6b14"),
    ]
    for cx, cy, w, h, label, color in nodes:
        box = FancyBboxPatch((cx-w/2, cy-h/2), w, h,
                             boxstyle="round,pad=0.08,rounding_size=0.12",
                             edgecolor=color, facecolor="white", linewidth=1.8)
        ax.add_patch(box)
        ax.text(cx, cy, label, ha="center", va="center", fontsize=10.5,
                weight="bold" if "E" in label or "Source" in label else "normal", color=color)
    for a, b in [(2.18, 2.68), (4.63, 5.02), (7.08, 7.62)]:
        ax.add_patch(FancyArrowPatch((a, 4.1), (b, 4.1), arrowstyle="-|>",
                                     mutation_scale=15, linewidth=1.6, color="#0d8f88"))
    ax.add_patch(FancyArrowPatch((9.88, 4.1), (10.65, 4.1), arrowstyle="-|>",
                                 mutation_scale=15, linewidth=1.6, color="#0d8f88"))
    ax.text(11.9, 5.15, "Selective decision", ha="center", fontsize=12, weight="bold", color="#172d54")
    decisions = [(10.75, 3.45, "KEEP_VERIFIED", "#172d54"),
                 (11.9, 2.25, "RECONCILE", "#0d8f88"),
                 (13.05, 3.45, "ABSTAIN", "#b73636")]
    for cx, cy, label, color in decisions:
        box = FancyBboxPatch((cx-.75, cy-.36), 1.5, .72,
                             boxstyle="round,pad=0.05,rounding_size=0.1",
                             edgecolor=color, facecolor="white", linewidth=1.5)
        ax.add_patch(box); ax.text(cx, cy, label, ha="center", va="center", fontsize=8.8, weight="bold", color=color)
        ax.add_patch(FancyArrowPatch((11.9, 4.55), (cx, cy+.4), arrowstyle="-|>", mutation_scale=11,
                                     linewidth=1.2, color=color))
    ax.text(6.9, 1.0, "Không thay đổi giá trị tài chính · Không dùng Gold/query để suy ngược kỳ · Không phát hành partial mapping",
            ha="center", fontsize=10.5, color="#5d6d7e")
    fig.savefig(ASSETS / "sgstr_workflow.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_slm_workflow():
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=180)
    ax.set_xlim(0, 13); ax.set_ylim(0, 6.5); ax.axis("off")
    ax.text(.55, 6.0, "Hướng mở rộng: SLM đề xuất — SG-STR kiểm chứng",
            fontsize=22, weight="bold", color="#172d54")
    nodes = [
        (1.5, 3.25, "PDF + Table Context", "#172d54"),
        (4.4, 3.25, "SLM đề xuất\ntemporal hypothesis", "#6b4f9b"),
        (7.4, 3.25, "SG-STR kiểm chứng\nalignment · scope · C7/C8", "#0d8f88"),
        (10.5, 3.25, "KEEP / RECONCILE\n/ ABSTAIN", "#172d54"),
    ]
    for cx, cy, label, color in nodes:
        box = FancyBboxPatch((cx-1.05, cy-.72), 2.1, 1.44,
                             boxstyle="round,pad=0.08,rounding_size=0.12",
                             edgecolor=color, facecolor="white", linewidth=1.8)
        ax.add_patch(box); ax.text(cx, cy, label, ha="center", va="center", fontsize=11, weight="bold", color=color)
    for a, b in [(2.6, 3.3), (5.5, 6.3), (8.5, 9.4)]:
        ax.add_patch(FancyArrowPatch((a, 3.25), (b, 3.25), arrowstyle="-|>", mutation_scale=15,
                                     linewidth=1.6, color="#0d8f88"))
    ax.text(6.5, 1.25, "SLM không tự quyết định RECONCILE; mọi hypothesis vẫn phải có source proof hợp lệ",
            ha="center", fontsize=11.5, color="#5d6d7e")
    fig.savefig(ASSETS / "slm_extension_workflow.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def add_related_work_table(slide):
    rows, cols = 5, 3
    table = slide.shapes.add_table(rows, cols, Inches(.65), Inches(1.35), Inches(12.0), Inches(4.75)).table
    table.columns[0].width = Inches(2.35)
    table.columns[1].width = Inches(4.45)
    table.columns[2].width = Inches(5.20)
    data = [
        ("Công trình", "Nội dung nghiên cứu", "Khoảng trống so với SG-STR"),
        ("HiTab (2022)\nTRH2TQA (2025)", "Hiểu bảng phân cấp và quan hệ giữa header–ô dữ liệu.", "Không tập trung xác minh và sửa temporal provenance đã trích xuất."),
        ("FINSTRUCT (2026)", "Khôi phục cấu trúc logic của số liệu tài chính bằng parsing và LLM.", "Thời gian chỉ là một phần đầu ra; không trực tiếp giải typed temporal reconciliation từ PDF."),
        ("MRAG (2025)", "Truy hồi và xếp hạng bằng chứng theo nội dung và thời gian.", "Tập trung chọn bằng chứng, không chuyên kiểm chứng temporal metadata của từng giá trị bảng."),
        ("SelectiveNet (2019)", "Cho phép mô hình từ chối khi dự đoán không đủ tin cậy.", "Cung cấp nguyên lý selective prediction, không kiểm chứng kỳ bằng cấu trúc PDF."),
    ]
    for r in range(rows):
        for c in range(cols):
            cell = table.cell(r, c); cell.text = data[r][c]
            cell.margin_left = cell.margin_right = Inches(.08)
            cell.margin_top = cell.margin_bottom = Inches(.05)
            cell.fill.solid(); cell.fill.fore_color.rgb = NAVY if r == 0 else (LIGHT_TEAL if r % 2 else WHITE)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if r == 0 else PP_ALIGN.LEFT
                for run in p.runs:
                    run.font.name = FONT; run.font.size = Pt(12.5 if r == 0 else 11.5)
                    run.font.bold = r == 0 or c == 0
                    run.font.color.rgb = WHITE if r == 0 else BLACK
    text(slide, "Khoảng trống: chưa tập trung trực tiếp vào đối chiếu PDF nguồn để hiệu chỉnh có chọn lọc kỳ của từng giá trị đã truy xuất.",
         .75, 6.27, 11.7, .5, 12, TEAL, True, align=PP_ALIGN.CENTER, fill=PALE, radius=True)


def build():
    create_workflow(); create_slm_workflow()
    prs = Presentation(TEMPLATE); clear_slides(prs)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    text(slide, "PHƯƠNG PHÁP ĐỀ XUẤT", .65, .55, 4, .35, 13, TEAL, True)
    text(slide, "SG-STR", .65, 1.25, 5.3, .75, 36, NAVY, True)
    text(slide, "Source-Grounded Selective Temporal Reconciliation", .68, 2.05, 10.8, .55, 21, NAVY, True)
    text(slide, "Xác minh và hiệu chỉnh kỳ thời gian của bằng chứng\ntrong hệ thống hỏi–đáp báo cáo tài chính", .68, 3.0, 10.7, .9, 18, BLACK)
    text(slide, "Tổng quan vấn đề · Related Work · Workflow · Kết quả bước đầu · Hướng phát triển", .68, 5.62, 11.1, .42, 13, MID)
    text(slide, "18/11/2026", 10.35, 6.72, 2.25, .3, 11, WHITE, True, PP_ALIGN.CENTER, fill=TEAL, radius=True)

    s = add_slide(prs, "Truy xuất đúng giá trị chưa bảo đảm đúng kỳ", "Bối cảnh", 2)
    bullets(s, [
        "Financial QA cần đồng thời đúng chỉ tiêu, giá trị và kỳ thời gian.",
        "Trong PDF, quan hệ giữa giá trị–cột–header có thể bị mất do bảng nhiều tầng hoặc OCR.",
        "Một ngày có thể là thời điểm số dư hoặc chỉ là ngày kết thúc của một khoảng phát sinh.",
        "Các nhãn Năm nay, Năm trước và Số đầu kỳ chỉ có nghĩa khi đặt trong đúng ngữ cảnh bảng.",
        "Hệ quả: bằng chứng đúng nội dung có thể bị lọc bỏ hoặc xếp hạng không phù hợp.",
    ], .72, 1.35, 6.3, 5.2, 14)
    text(s, "VẤN ĐỀ CỐT LÕI", 7.45, 1.5, 4.7, .38, 12, TEAL, True, PP_ALIGN.CENTER)
    text(s, "Đúng số liệu\n≠\nĐúng kỳ thời gian", 7.45, 2.05, 4.7, 1.65, 26, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, TEAL, True)
    text(s, "Temporal provenance sai làm sai quyết định lọc và xếp hạng bằng chứng.", 7.65, 4.12, 4.3, .85, 15, RED, True, PP_ALIGN.CENTER)

    s = add_slide(prs, "Một ngày — hai ngữ nghĩa thời gian", "Ví dụ", 3)
    text(s, "Parent header", .75, 1.35, 2.0, .35, 11, MID, True)
    text(s, "Kỳ 9 tháng kết thúc ngày", 2.45, 1.28, 5.0, .5, 17, NAVY, True, fill=PALE, radius=True)
    text(s, "Child header", .75, 2.15, 2.0, .35, 11, MID, True)
    text(s, "30/09/2025", 2.45, 2.08, 5.0, .5, 17, NAVY, True, fill=PALE, radius=True)
    text(s, "Nếu chỉ đọc child header", .82, 3.18, 5.1, .38, 12, RED, True, PP_ALIGN.CENTER)
    text(s, "POINT_IN_TIME\n2025-09-30", .9, 3.7, 4.8, 1.35, 22, RED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, RED, True)
    text(s, "Khi khôi phục đủ parent–child", 7.15, 3.18, 5.1, .38, 12, TEAL, True, PP_ALIGN.CENTER)
    text(s, "RANGE\n2025-01-01 → 2025-09-30", 7.25, 3.7, 4.8, 1.35, 22, TEAL, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, TEAL, True)
    text(s, "Ngày được nhận diện đúng chưa đủ; hệ thống phải xác minh temporal semantics và phạm vi áp dụng.", .8, 5.72, 11.7, .55, 13, NAVY, True, PP_ALIGN.CENTER, fill=LIGHT_TEAL, radius=True)

    s = add_slide(prs, "Related Work và khoảng trống nghiên cứu", "Related Work", 4)
    add_related_work_table(s)

    s = add_slide(prs, "Khoảng trống và câu hỏi nghiên cứu", "Bài toán", 5, [
        "Các nghiên cứu trước đã giải quyết hiểu bảng, khôi phục cấu trúc, truy hồi theo thời gian và dự đoán có chọn lọc.",
        "Khoảng trống còn lại là xác minh kỳ thực sự của từng giá trị trong candidate đã truy xuất bằng PDF nguồn.",
        "Phương pháp cần sửa được provenance sai nhưng không phát hành một kỳ mới khi bằng chứng còn thiếu hoặc mâu thuẫn.",
    ])
    text(s, "CÂU HỎI NGHIÊN CỨU", 1.25, 4.48, 10.7, .38, 12, TEAL, True, PP_ALIGN.CENTER)
    text(s, "Làm thế nào hiệu chỉnh temporal provenance sai\nmà vẫn hạn chế các quyết định thiếu bằng chứng nguồn?",
         1.25, 4.95, 10.7, 1.05, 21, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, TEAL, True)

    s = add_slide(prs, "Phương pháp đề xuất: SG-STR", "Phương pháp", 6, [
        "Xác minh và hiệu chỉnh có chọn lọc kỳ thời gian của từng giá trị số trong table-row candidate.",
        "Không thực hiện lại retrieval và không thay đổi giá trị tài chính.",
        "Đối chiếu candidate với PDF/OCR để dựng quan hệ Value → Column → Header → Period.",
        "Chỉ phát hành kỳ khi mapping đầy đủ, duy nhất và truy vết được về nguồn.",
        "Khi bằng chứng chưa đủ, hệ thống ABSTAIN thay vì suy đoán.",
    ])
    text(s, "Source-grounded", .95, 5.72, 3.25, .48, 14, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, TEAL, radius=True)
    text(s, "Structure-aware", 4.55, 5.72, 3.25, .48, 14, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, NAVY, radius=True)
    text(s, "Selective", 8.15, 5.72, 3.25, .48, 14, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, GOLD, radius=True)

    s = add_slide(prs, "Workflow của SG-STR", "Workflow", 7)
    bullets(s, [
        "E1 định vị đúng dòng và vùng bảng nguồn.",
        "E2 khôi phục quan hệ giữa giá trị, cột, header và kỳ chuẩn.",
        "Source validation kiểm tra applicability, C8, C7 và tính đầy đủ atomic.",
        "Kết quả cuối là KEEP_VERIFIED, RECONCILE hoặc ABSTAIN.",
    ], .72, 1.25, 4.3, 4.9, 12.5)
    s.shapes.add_picture(str(ASSETS / "sgstr_workflow.png"), Inches(4.95), Inches(1.3), width=Inches(7.6))

    s = add_slide(prs, "Các thành phần chính", "Cơ chế", 8)
    cards = [
        ("E1", "Định vị dòng nguồn", "BBox · row label · ordered values · table context", TEAL),
        ("E2", "Khôi phục kỳ", "Value → Column → Parent/Child header → POINT/RANGE", NAVY),
        ("C8 / C7", "Kiểm tra an toàn", "Parent coverage · child/parent conflict · source scope", GOLD),
        ("Decision", "Hiệu chỉnh có chọn lọc", "KEEP_VERIFIED · RECONCILE · ABSTAIN", RED),
    ]
    for i, (tag, title, body, color) in enumerate(cards):
        x = .72 + (i % 2) * 6.05; y = 1.45 + (i // 2) * 2.55
        text(s, tag, x, y, 1.25, .48, 15, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, color, radius=True)
        text(s, title, x+1.48, y, 4.2, .45, 17, NAVY, True)
        text(s, body, x+.12, y+.75, 5.55, 1.1, 13, BLACK, False, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, line=color, radius=True)

    s = add_slide(prs, "Kết quả bước đầu và giới hạn", "Đánh giá", 9)
    text(s, "KẾT QUẢ TRÊN ADAPTATION/DEV", .72, 1.28, 5.6, .36, 12, TEAL, True, PP_ALIGN.CENTER)
    data = [("Accuracy ban đầu", "58,15%"), ("Accuracy sau SG-STR", "68,17%"),
            ("Mismatch sửa đúng", "193/806"), ("Wrong publications", "34")]
    for i, (label, val) in enumerate(data):
        y = 1.85 + i*.88
        text(s, label, .85, y, 3.55, .58, 13, NAVY, True, fill=PALE, radius=True)
        text(s, val, 4.55, y, 1.55, .58, 17, TEAL if i != 3 else RED, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, WHITE, TEAL if i != 3 else RED, True)
    text(s, "Đây là dữ liệu phát triển, chưa phải đánh giá độc lập cuối cùng.", .88, 5.55, 5.2, .55, 11, MID, False, PP_ALIGN.CENTER)
    text(s, "HẠN CHẾ HIỆN TẠI", 6.82, 1.28, 5.6, .36, 12, GOLD, True, PP_ALIGN.CENTER)
    bullets(s, [
        "Rule coverage còn giới hạn với cấu trúc và cách diễn đạt mới.",
        "OCR hoặc geometry thiếu làm mất khả năng xác minh header scope.",
        "ABSTAIN gồm cả ca thật sự mơ hồ và ca collector chưa khai thác được bằng chứng.",
        "Các safety conditions chưa loại bỏ hoàn toàn wrong publication.",
        "Tồn tại đánh đổi giữa coverage và độ tin cậy phát hành.",
    ], 6.9, 1.85, 5.25, 4.25, 13)

    s = add_slide(prs, "Hướng phát triển: Rule-Guided SLM", "Hướng mở rộng", 10)
    bullets(s, [
        "SLM đề xuất temporal hypothesis cho cấu trúc mà rule chưa phân giải được.",
        "SG-STR vẫn kiểm chứng alignment, source scope, conflict và completeness.",
        "SLM không tự quyết định RECONCILE.",
        "Mục tiêu: giảm ABSTAIN do giới hạn diễn giải mà vẫn giữ khả năng truy vết.",
        "Đây là giả thuyết nghiên cứu, cần đánh giá trên PDF độc lập.",
    ], .72, 1.25, 4.5, 5.2, 12.5)
    s.shapes.add_picture(str(ASSETS / "slm_extension_workflow.png"), Inches(5.0), Inches(1.35), width=Inches(7.4))

    s = add_slide(prs, "Thông điệp kết luận", "Kết luận", 11)
    text(s, "Financial QA cần bằng chứng đúng kỳ thời gian,\nkhông chỉ đúng nội dung.", 1.1, 1.45, 11.1, 1.0, 25, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(s, "SG-STR", 4.85, 2.85, 3.6, .62, 22, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, TEAL, radius=True)
    text(s, "Xác minh từ PDF nguồn\n+\nKhôi phục theo cấu trúc bảng\n+\nTừ chối khi thiếu bằng chứng",
         3.15, 3.75, 7.0, 2.1, 18, NAVY, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, PALE, TEAL, True)
    text(s, "Hướng SLM nhằm mở rộng khả năng diễn giải; SG-STR vẫn giữ vai trò kiểm chứng và kiểm soát rủi ro.",
         1.35, 6.25, 10.65, .48, 12.5, MID, False, PP_ALIGN.CENTER)

    prs.save(TARGET)
    print(TARGET)


if __name__ == "__main__":
    build()
