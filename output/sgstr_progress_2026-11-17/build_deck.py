from pathlib import Path
import math

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
TEMPLATE = ROOT / "progress_template.pptx"
PPTX_OUT = OUT / "Bao_cao_tien_do_SGSTR_17-11-2026.pptx"

NAVY = RGBColor(23, 45, 84)
TEAL = RGBColor(13, 143, 136)
LIGHT_TEAL = RGBColor(225, 246, 243)
PALE = RGBColor(242, 246, 250)
MID = RGBColor(93, 109, 126)
RED = RGBColor(190, 55, 55)
WHITE = RGBColor(255, 255, 255)
BLACK = RGBColor(25, 31, 38)
FONT = "Aptos"


def clear_slides(prs):
    for slide_id in list(prs.slides._sldIdLst):
        rel_id = slide_id.rId
        prs.part.drop_rel(rel_id)
        prs.slides._sldIdLst.remove(slide_id)


def add_text(slide, text, x, y, w, h, size=14, color=BLACK, bold=False,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0.04,
             fill=None, line=None, radius=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    box = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.background() if fill is None else (box.fill.solid(), setattr(box.fill.fore_color, "rgb", fill))
    if line is None:
        box.line.fill.background()
    else:
        box.line.color.rgb = line
        box.line.width = Pt(1)
    tf = box.text_frame
    tf.clear()
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def add_bullets(slide, items, x, y, w, h, size=14, color=BLACK, level_gap=0.22,
                bullet_color=None):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    first = True
    for item in items:
        if isinstance(item, tuple):
            level, text = item
        else:
            level, text = 0, item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = text
        p.level = level
        p.font.name = FONT
        p.font.size = Pt(size if level == 0 else size - 1)
        p.font.color.rgb = color
        p.space_after = Pt(5 if level == 0 else 3)
        p.line_spacing = 1.05
        p.text = ("• " if level == 0 else "– ") + text
    return box


def add_header(slide, title, section, page):
    add_text(slide, section.upper(), 0.55, 0.18, 3.0, 0.25, 9, TEAL, True)
    add_text(slide, title, 0.55, 0.48, 11.9, 0.48, 24, NAVY, True)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.02), Inches(12.2), Inches(0.025))
    line.fill.solid(); line.fill.fore_color.rgb = TEAL; line.line.fill.background()
    add_text(slide, str(page), 12.35, 7.12, 0.35, 0.18, 8, MID, False, PP_ALIGN.RIGHT)


def add_placeholder(slide, filename, x, y, w, h, kind="BIỂU ĐỒ"):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid(); box.fill.fore_color.rgb = PALE
    box.line.color.rgb = TEAL; box.line.width = Pt(1.2)
    tf = box.text_frame; tf.clear(); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = f"VỊ TRÍ CHÈN {kind}\n{filename}"
    r.font.name = FONT; r.font.size = Pt(13); r.font.bold = True; r.font.color.rgb = TEAL
    return box


def title_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(slide, "BÁO CÁO TIẾN ĐỘ", 0.65, 0.55, 4.0, 0.35, 13, TEAL, True)
    add_text(slide, "Hoàn thiện SG-STR:\nđịnh vị nguồn, khôi phục kỳ và kiểm soát an toàn", 0.65, 1.25, 11.8, 1.5, 32, NAVY, True)
    add_text(slide, "Tổng hợp cơ chế ABC → Semantic V1/V2/V3 → các giai đoạn A/B/C\nvà thực nghiệm lựa chọn trọng số E1", 0.68, 3.15, 10.8, 0.9, 17, BLACK)
    add_text(slide, "Bùi Thái Sơn – Phùng Thế Tài", 0.68, 5.6, 5.4, 0.35, 14, NAVY, True)
    add_text(slide, "Ngày 17/11/2026", 0.68, 6.05, 4.0, 0.3, 12, MID)
    add_text(slide, "Tiến độ nghiên cứu", 10.0, 6.75, 2.7, 0.3, 11, WHITE, True, PP_ALIGN.CENTER, fill=TEAL, radius=True)
    return slide


def content_slide(prs, title, section, page, bullets=None, placeholder=None, note=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, title, section, page)
    if bullets:
        bx = 0.7
        bw = 6.0 if placeholder else 11.8
        add_bullets(slide, bullets, bx, 1.25, bw, 5.55, 14)
    if placeholder:
        add_placeholder(slide, *placeholder)
    if note:
        add_text(slide, note, 0.72, 6.72, 11.5, 0.32, 10.5, MID)
    return slide


def draw_flow(path, nodes, title, subtitle=None):
    fig, ax = plt.subplots(figsize=(14, 7.2), dpi=180)
    ax.set_xlim(0, 14); ax.set_ylim(0, 7.2); ax.axis("off")
    ax.text(0.5, 6.75, title, fontsize=22, weight="bold", color="#172d54")
    if subtitle:
        ax.text(0.5, 6.35, subtitle, fontsize=11, color="#5d6d7e")
    n = len(nodes)
    xs = [1.15 + i * (11.7 / max(n - 1, 1)) for i in range(n)]
    y = 3.2
    for i, (heading, body, color) in enumerate(nodes):
        w, h = 1.95, 1.55
        box = FancyBboxPatch((xs[i]-w/2, y-h/2), w, h,
                             boxstyle="round,pad=0.08,rounding_size=0.12",
                             linewidth=1.7, edgecolor=color, facecolor="#ffffff")
        ax.add_patch(box)
        ax.text(xs[i], y+0.25, heading, ha="center", va="center", fontsize=12, weight="bold", color=color)
        ax.text(xs[i], y-0.25, body, ha="center", va="center", fontsize=8.7, color="#1f2933", wrap=True)
        if i < n-1:
            ax.add_patch(FancyArrowPatch((xs[i]+w/2+0.04, y), (xs[i+1]-w/2-0.04, y),
                                         arrowstyle="-|>", mutation_scale=14, linewidth=1.5, color="#0d8f88"))
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def make_assets():
    plt.rcParams["font.family"] = "DejaVu Sans"
    draw_flow(ASSETS / "01_sgstr_current_pipeline.png", [
        ("Candidate", "table_row + PDF/OCR\n+ provenance đã trích", "#172d54"),
        ("E1", "Định vị đúng dòng\nvà vùng bảng", "#0d8f88"),
        ("E2", "Value → cột → header\n→ kỳ chuẩn", "#0d8f88"),
        ("C8", "Kiểm tra phạm vi\nparent header", "#9b6b14"),
        ("C7", "Kiểm tra xung đột\nngữ nghĩa kỳ", "#9b6b14"),
        ("Quyết định", "KEEP / RECONCILE\nABSTAIN / SKIP", "#172d54"),
    ], "Luồng hoạt động hiện tại của SG-STR",
       "Mọi kỳ phát hành phải đầy đủ, duy nhất và truy vết được về nguồn")

    draw_flow(ASSETS / "02_sgstr_version_evolution.png", [
        ("ABC", "Nguồn trực tiếp\nstart–end\nduration có scope", "#6b7280"),
        ("Semantic V1", "Phân giải POINT/RANGE\ntrước khi phát hành", "#0d8f88"),
        ("Semantic V2", "Siết table scope\nlocal cue + quý rõ", "#0d8f88"),
        ("Semantic V3", "Kỳ tương đối\nheader path + lịch tài chính", "#172d54"),
        ("A / B / C", "Gate phát hành\ncomposition theo cột\nparent membership", "#9b6b14"),
    ], "Quá trình hoàn thiện E2 Semantic",
       "Mỗi phiên bản giải quyết một điểm yếu của phiên bản trước; không thay đổi E1")

    draw_flow(ASSETS / "03_e1_scoring_signals.png", [
        ("B", "Vị trí / bbox\nđúng vùng nguồn", "#0d8f88"),
        ("L", "Nhãn dòng\nđúng chỉ tiêu", "#172d54"),
        ("V", "Dãy giá trị\nđúng thứ tự", "#9b6b14"),
        ("T", "Tiêu đề / ngữ cảnh\nđúng bảng", "#8b3a62"),
        ("S", "Điểm tổng hợp\n+ threshold + margin", "#172d54"),
    ], "Bốn tín hiệu định vị dòng nguồn trong E1",
       "Bổ sung cho nhau: vị trí vật lý + ý nghĩa dòng + định danh số liệu + ngữ cảnh bảng")

    # E1 optimization comparison
    labels = ["Top-1\naccuracy", "Accepted\nprecision", "Acceptance\nrate", "Correct accepted\nrate"]
    baseline = [98.18, 98.17, 99.54, 97.72]
    selected = [98.18, 99.06, 97.27, 96.36]
    x = range(len(labels)); width = 0.36
    fig, ax = plt.subplots(figsize=(11, 6), dpi=180)
    ax.bar([i-width/2 for i in x], baseline, width, label="Baseline", color="#172d54")
    ax.bar([i+width/2 for i in x], selected, width, label="Cấu hình development", color="#0d8f88")
    ax.set_ylim(90, 100.5); ax.set_ylabel("Tỷ lệ (%)"); ax.set_xticks(list(x), labels)
    ax.set_title("E1: tối ưu không tăng Top-1, chỉ thay đổi mức chấp nhận", weight="bold")
    ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(ASSETS / "04_e1_optimization_outcome.png", facecolor="white"); plt.close(fig)

    # ABC vs semantic
    metrics = ["Correct sets", "Corrected\nmismatches", "Value mapping\naccuracy", "Source mapping\nprecision"]
    abc = [88.3005, 80.4527, 89.1843, 98.4814]
    sem = [90.7635, 84.5679, 91.3595, 100.0]
    fig, ax = plt.subplots(figsize=(11, 6), dpi=180)
    ax.bar([i-width/2 for i in x], abc, width, label="ABC", color="#6b7280")
    ax.bar([i+width/2 for i in x], sem, width, label="Semantic V3", color="#0d8f88")
    ax.set_ylim(75, 102); ax.set_ylabel("Tỷ lệ (%)"); ax.set_xticks(list(x), metrics)
    ax.set_title("ABC và Semantic V3 trên cùng 812 records", weight="bold")
    ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(ASSETS / "05_abc_vs_semantic_metrics.png", facecolor="white"); plt.close(fig)

    # Safety errors
    cats = ["Wrong\nRECONCILE", "Incorrect\nKEEP", "False\ncorrection"]
    abc_e = [4, 8, 0]; sem_e = [0, 0, 0]
    xx = range(3)
    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=180)
    ax.bar([i-width/2 for i in xx], abc_e, width, label="ABC", color="#b93737")
    ax.bar([i+width/2 for i in xx], sem_e, width, label="Semantic V3", color="#0d8f88")
    ax.set_ylabel("Số records"); ax.set_xticks(list(xx), cats); ax.set_ylim(0, 9)
    ax.set_title("Lỗi phát hành được giảm trong Semantic V3", weight="bold")
    ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(ASSETS / "06_abc_vs_semantic_safety.png", facecolor="white"); plt.close(fig)

    # Adaptation/dev decisions
    cats = ["KEEP", "RECONCILE", "ABSTAIN"]
    vals = [698, 224, 1004]
    colors = ["#172d54", "#0d8f88", "#b8c2cc"]
    fig, ax = plt.subplots(figsize=(9, 5.5), dpi=180)
    bars = ax.bar(cats, vals, color=colors)
    ax.bar_label(bars, padding=3); ax.set_ylabel("Số records Gold approved")
    ax.set_title("Semantic V3 + A/B/C trên adaptation/dev (1.926 records)", weight="bold")
    ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(ASSETS / "07_adaptation_dev_decisions.png", facecolor="white"); plt.close(fig)

    # bottleneck
    cats = ["E1 PASS", "E2 PASS", "Final correct", "Mismatch corrected"]
    vals = [98.76, 47.68, 68.17, 23.95]
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=180)
    bars = ax.bar(cats, vals, color=["#172d54", "#9b6b14", "#0d8f88", "#b8c2cc"])
    ax.bar_label(bars, fmt="%.2f%%", padding=3); ax.set_ylim(0, 105); ax.set_ylabel("Tỷ lệ (%)")
    ax.set_title("Nút thắt hiện tại nằm ở E2, không phải E1", weight="bold")
    ax.grid(axis="y", alpha=.2)
    fig.tight_layout(); fig.savefig(ASSETS / "08_e1_e2_bottleneck.png", facecolor="white"); plt.close(fig)

    # Stage A/B/C flat result
    stages = ["V3 trước A", "Sau A", "Sau B", "Sau C"]
    final_acc = [68.17, 68.17, 68.17, 68.17]
    e2_cov = [47.68, 47.68, 47.68, 47.68]
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=180)
    ax.plot(stages, final_acc, marker="o", linewidth=2.5, label="Final correct (%)", color="#0d8f88")
    ax.plot(stages, e2_cov, marker="o", linewidth=2.5, label="E2 PASS (%)", color="#9b6b14")
    ax.set_ylim(40, 75); ax.set_ylabel("Tỷ lệ (%)"); ax.grid(alpha=.2); ax.legend(frameon=False)
    ax.set_title("A/B/C tăng độ chặt của contract nhưng chưa tăng coverage", weight="bold")
    fig.tight_layout(); fig.savefig(ASSETS / "09_stage_abc_outcome.png", facecolor="white"); plt.close(fig)


def build_pptx():
    prs = Presentation(TEMPLATE)
    clear_slides(prs)
    title_slide(prs)
    p = 2
    content_slide(prs, "Phạm vi công việc trong đợt", "Tổng quan", p, [
        "Rà soát lại toàn bộ cơ chế SG-STR từ định vị nguồn đến quyết định cuối.",
        "Tách rõ nhánh ABC và các phiên bản Semantic V1, V2, V3; xác định vấn đề mỗi phiên bản giải quyết.",
        "Thử nghiệm lựa chọn trọng số E1 trên fixed Top-5 và đánh giá đúng ý nghĩa của kết quả.",
        "Hoàn thiện ba lớp A/B/C sau Semantic V3: gate phát hành, header theo cột và parent membership.",
        "Chạy so sánh ABC–Semantic trên cùng 812 records và phân tích adaptation/dev 1.926 records.",
    ]); p += 1
    content_slide(prs, "Vấn đề nghiên cứu mà SG-STR cần xử lý", "Bối cảnh", p, [
        "Bằng chứng có thể chứa đúng chỉ tiêu và giá trị nhưng bị gắn sai kỳ do bảng nhiều tầng, OCR tách/gộp header hoặc thiếu ngữ cảnh.",
        "Khi provenance được dùng để lọc và xếp hạng, lỗi kỳ làm bằng chứng liên quan bị loại hoặc xếp sai vị trí.",
        "Mục tiêu không phải sửa mọi candidate bằng mọi giá, mà giảm lỗi chọn bằng chứng do temporal provenance sai.",
        "SG-STR chỉ phát hành kỳ mới khi quan hệ giá trị–cột–header–kỳ được xác minh từ PDF; còn mơ hồ thì từ chối.",
    ]); p += 1
    content_slide(prs, "Luồng hoạt động hiện tại", "Cơ chế", p, [
        "Candidate không phải table_row được SKIP.",
        "E1 khóa dòng nguồn và vùng bảng; E2 khôi phục ánh xạ kỳ theo từng giá trị.",
        "C8 kiểm tra parent header chỉ áp dụng đúng nhóm cột; C7 kiểm tra xung đột child–parent.",
        "Kết quả nguồn trùng provenance cũ → KEEP; khác nhưng đủ căn cứ → RECONCILE; thiếu bằng chứng → ABSTAIN.",
    ], ("01_sgstr_current_pipeline.png", 6.85, 1.42, 5.65, 4.8, "SƠ ĐỒ")); p += 1
    content_slide(prs, "E1 – Định vị dòng nguồn", "Cơ chế", p, [
        "Tạo các dòng nguồn ứng viên từ vùng PDF/OCR và so sánh với candidate đã truy hồi.",
        "Chấm điểm từng dòng bằng bốn tín hiệu B, L, V, T sau khi chuẩn hóa Unicode, dấu phân nhóm và dấu âm.",
        "Chỉ chấp nhận Top-1 khi điểm tổng vượt ngưỡng, các gate tối thiểu đạt và khoảng cách với Top-2 đủ rõ.",
        "Output gồm dòng nguồn, bbox, vùng bảng, điểm thành phần và reason code; không dùng Gold hay query period.",
        "Công thức hiện hành: S = 0,25B + 0,30L + 0,40V + 0,05T.",
    ]); p += 1
    content_slide(prs, "Tại sao E1 dùng B, L, V và T?", "E1", p, [
        "B – vị trí hình học: ưu tiên dòng nằm đúng vùng bbox và đúng vị trí dọc trong trang.",
        "L – nhãn dòng: xác nhận đúng chỉ tiêu kế toán, tránh nhầm các dòng có số tương tự.",
        "V – dãy giá trị có thứ tự: là dấu hiệu nhận dạng mạnh khi nhãn lặp lại ở nhiều bảng.",
        "T – tiêu đề/ngữ cảnh bảng: tách các dòng cùng tên xuất hiện ở các phần khác nhau.",
        "Bốn tín hiệu bổ sung cho nhau; không tín hiệu đơn lẻ nào đủ ổn định cho mọi cấu trúc PDF.",
    ], ("03_e1_scoring_signals.png", 6.85, 1.42, 5.65, 4.8, "SƠ ĐỒ")); p += 1
    content_slide(prs, "Thiết kế thực nghiệm trọng số E1", "E1", p, [
        "Population: 878 Gold records; 862/878 dòng Gold xuất hiện trong fixed Top-5.",
        "Coarse grid bước 0,05: 1.771 bộ trọng số; fine search bước 0,01: 491 bộ.",
        "Sau khi chọn trọng số, thử 25 cặp threshold–margin; giữ nguyên các gate E1 khác.",
        "Mục tiêu safety-first: giảm sai trong các quyết định được chấp nhận, không chỉ tối đa Top-1.",
        "Giới hạn: candidate pool đã cố định theo baseline và toàn bộ là development data.",
    ]); p += 1
    content_slide(prs, "Kết quả thực nghiệm E1", "E1", p, [
        "Top-1 accuracy không đổi: 98,18%; conditional Top-1 khi Gold có trong Top-5 đạt 100%.",
        "Cấu hình thử nghiệm: 0,29B + 0,65L + 0,01V + 0,05T; threshold 0,80; margin 0,10.",
        "Chấp nhận sai giảm 16 → 8, nhưng chấp nhận đúng cũng giảm 858 → 846; ABSTAIN tăng 4 → 24.",
        "Selective risk giảm 1,83% → 0,94%; acceptance rate giảm 99,54% → 97,27%.",
        "Kết luận: cải thiện nằm ở gate ACCEPT/ABSTAIN, không phải khả năng xếp đúng dòng nguồn.",
    ], ("04_e1_optimization_outcome.png", 7.0, 1.55, 5.4, 4.65, "BIỂU ĐỒ")); p += 1
    content_slide(prs, "Quyết định sau thực nghiệm E1", "E1", p, [
        "Giữ bộ trọng số gốc 0,25/0,30/0,40/0,05 làm cấu hình hiện hành.",
        "Không gọi bộ 0,29/0,65/0,01/0,05 là bộ trọng số tối ưu phổ quát.",
        "Lý do: fixed Top-5 đã tạo trần; 16 Gold rows nằm ngoài pool không thể cứu bằng đổi trọng số.",
        "Trọng số V giảm còn 0,01 có nguy cơ bám đặc thù dữ liệu nhãn dòng lặp ít.",
        "Thực nghiệm vẫn có giá trị: cho thấy threshold quyết định risk–coverage mạnh hơn weight ranking trên population này.",
    ]); p += 1
    content_slide(prs, "E2 – Khôi phục kỳ theo cấu trúc nguồn", "Cơ chế", p, [
        "Input là dòng và vùng bảng đã được E1 khóa; E2 không tìm lại nguồn.",
        "Ánh xạ từng value_index tới cột số bằng bbox và thứ tự ngang.",
        "Thu thập child header, parent/multiline header, table title và ngữ cảnh trang có phạm vi.",
        "Tạo header path: Table → Parent → Child → Numeric column.",
        "Phân giải POINT_IN_TIME hoặc RANGE; chuẩn hóa canonical period; một value chưa rõ làm toàn record FAIL.",
        "Chỉ mapping đã hoàn tất mới đi qua C8, C7 và decision policy.",
    ]); p += 1
    content_slide(prs, "Các phiên bản E2 khác nhau ở đâu?", "E2", p, [
        "ABC: dùng explicit source row, same-column start/end và scoped duration endpoint.",
        "Semantic V1: không coi ngày đã parse là ngữ nghĩa cuối; xác minh AS_OF/DURATION trước khi tạo POINT/RANGE.",
        "Semantic V2: yêu cầu cue nằm trong table scope, bổ sung local cues và xử lý quý rõ ràng.",
        "Semantic V3: xử lý nhãn tương đối, sibling header paths, comparative relation và fiscal calendar.",
        "A/B/C sau V3: siết phát hành, chuyển parser sang theo cột và đưa membership vào C8.",
    ], ("02_sgstr_version_evolution.png", 6.85, 1.42, 5.65, 4.8, "SƠ ĐỒ")); p += 1
    content_slide(prs, "ABC – Mốc đối chứng trước Semantic", "E2", p, [
        "A: ngày tuyệt đối + cue snapshot ở dòng/bảng → POINT khi có căn cứ cục bộ.",
        "B: ghép start và end duy nhất trong cùng cột → RANGE.",
        "C: duration cue có phạm vi + endpoint → suy start theo thời lượng được xác minh.",
        "Ưu điểm: khôi phục được nhiều trường hợp trực tiếp, cấu trúc đơn giản và dễ truy vết.",
        "Giới hạn: semantic và applicability chưa đủ chặt; một cue hợp lệ về hình thức vẫn có thể không áp dụng cho đúng bảng/cột.",
    ]); p += 1
    content_slide(prs, "Semantic V1 và V2 – Siết ngữ nghĩa và phạm vi", "E2", p, [
        "V1 thêm temporal semantic resolver: AS_OF tạo POINT; DURATION mới được phép tạo RANGE.",
        "V1 giữ start/end cùng cột và duration endpoint, nhưng chỉ sau khi ngữ nghĩa nguồn được xác minh.",
        "V2 yêu cầu reconstructed parent nằm trong table region và thu thêm cue cục bộ ở đúng phạm vi.",
        "V2 bổ sung explicit quarter header để tạo khoảng quý có start/end chuẩn.",
        "Mục tiêu chung: giảm trường hợp parser nhận ra ngày nhưng suy sai POINT/RANGE.",
    ]); p += 1
    content_slide(prs, "Semantic V3 – Quan hệ kỳ tương đối", "E2", p, [
        "Dựng scoped header paths và table-period context trước khi xử lý Năm nay/Năm trước.",
        "Chỉ dịch kỳ khi current period, comparative relation và sibling columns đều được xác minh.",
        "Dịch theo lịch tài chính, không trừ cứng 365 ngày; niên độ khác 01/01 cần bằng chứng riêng.",
        "Phục hồi đúng 18 records R100036–R100053 của một cấu trúc AAM lặp lại.",
        "Giới hạn: kết quả này chứng minh một pattern cụ thể, chưa chứng minh mọi comparative header.",
    ]); p += 1
    content_slide(prs, "Ba giai đoạn A/B/C sau Semantic V3", "Hoàn thiện", p, [
        "A – applicability gate: mọi kết quả PASS phải có source proof hợp lệ trước khi publish atomically.",
        "B – column-centric composition: tách token/span header theo bbox và liên kết với từng numeric column.",
        "C – parent membership: so sánh nhóm cột parent dự kiến với membership đã xác minh trước C8.",
        "44/44 tests của giai đoạn C đạt; không phát sinh regression mới trên adaptation/dev.",
        "A/B/C chưa làm tăng final accuracy hoặc E2 coverage; đóng góp chính là làm contract rõ và an toàn hơn.",
    ], ("09_stage_abc_outcome.png", 7.05, 1.55, 5.25, 4.55, "BIỂU ĐỒ")); p += 1
    content_slide(prs, "Kết quả ABC và Semantic V3 trên 812 records", "Kết quả", p, [
        "Correct period sets: 717/812 (88,30%) → 737/812 (90,76%).",
        "Corrected initial mismatches: 391/486 (80,45%) → 411/486 (84,57%).",
        "Value-level accuracy: 89,18% → 91,36%; source-mapping precision: 98,48% → 100%.",
        "Wrong RECONCILE: 4 → 0; incorrect KEEP: 8 → 0; false correction: 0 ở cả hai.",
        "Có 22 WRONG→CORRECT và 2 CORRECT→WRONG; không chỉ nhìn delta tổng hợp.",
    ], ("05_abc_vs_semantic_metrics.png", 7.0, 1.48, 5.35, 2.2, "BIỂU ĐỒ"));
    add_placeholder(prs.slides[-1], "06_abc_vs_semantic_safety.png", 7.0, 3.95, 5.35, 2.2, "BIỂU ĐỒ"); p += 1
    content_slide(prs, "Kết quả hiện tại trên adaptation/dev", "Kết quả", p, [
        "Gold approved: 1.926 records; 806 mismatch ban đầu.",
        "Final correct: 1.313/1.926 = 68,17%; sửa đúng 193/806 mismatch = 23,95%.",
        "Decision: KEEP 698; RECONCILE 224; ABSTAIN 1.004.",
        "E1 PASS 98,76% nhưng E2 PASS 47,68%: nút thắt chính hiện nằm ở khôi phục cấu trúc/ngữ nghĩa kỳ.",
        "Trong issued decisions vẫn có 3 wrong KEEP và 31 wrong RECONCILE; false correction=0 không đồng nghĩa không có wrong publication.",
    ], ("07_adaptation_dev_decisions.png", 7.0, 1.48, 5.35, 2.2, "BIỂU ĐỒ"));
    add_placeholder(prs.slides[-1], "08_e1_e2_bottleneck.png", 7.0, 3.95, 5.35, 2.2, "BIỂU ĐỒ"); p += 1
    content_slide(prs, "C7 và C8 – An toàn trước khi phát hành", "Safety", p, [
        "C7: không cho parent yếu ghi đè child period có ngữ nghĩa rõ; xung đột chưa phân giải → ABSTAIN.",
        "C8: parent chỉ chi phối các child columns có geometry/structure support; coverage thiếu → ABSTAIN.",
        "A/B/C đã truyền thêm membership metadata và có negative tests cho phạm vi parent.",
        "Giới hạn hiện tại: 0 published parent assignment có đầy đủ expected/covered membership trong dữ liệu adaptation/dev.",
        "Vì vậy có thể nói C8 đã được cài đặt và kiểm thử, nhưng chưa thể tuyên bố empirical strong-C8 coverage.",
    ]); p += 1
    content_slide(prs, "Những gì đã chứng minh và chưa chứng minh", "Đánh giá", p, [
        "Đã chứng minh: Semantic tốt hơn ABC trên population 812 records và loại bỏ lỗi phát hành quan sát được trong nhóm bắt buộc.",
        "Đã chứng minh: E1 hiện không cần đổi trọng số dựa trên fixed Top-5 experiment.",
        "Đã chứng minh: A/B/C không làm thay đổi kết quả adaptation/dev và các contract tests đạt.",
        "Chưa chứng minh: Semantic tổng quát với mọi kiểu comparative header hoặc niên độ phi dương lịch.",
        "Chưa chứng minh: C8 mạnh được kích hoạt đủ rộng trên dữ liệu thật.",
        "Chưa thể dùng kết quả adaptation/dev làm final held-out vì đã dùng để phát triển và audit.",
    ]); p += 1
    content_slide(prs, "Kế hoạch tiếp theo", "Kế hoạch", p, [
        "Chốt source snapshot riêng cho ABC, Semantic V3 và Semantic V3+A/B/C để phục vụ ablation.",
        "Không tiếp tục tối ưu coverage tùy ý trên adaptation/dev; chỉ sửa lỗi contract nếu có bằng chứng rõ.",
        "Chạy adaptation/test một lần sau khi khóa cơ chế; không dùng kết quả để chỉnh rule.",
        "Xây tập PDF độc lập mới chưa dùng trong thiết kế, annotation Gold không dựa vào output phương pháp.",
        "Đánh giá Extracted, ABC, Semantic và C2/Qwen trên cùng đầu vào–Gold; báo cáo accuracy, recovery, wrong publication, abstention và trace completeness.",
    ]); p += 1
    content_slide(prs, "Kết luận tiến độ", "Tổng kết", p, [
        "SG-STR đã chuyển từ các quy tắc khôi phục trực tiếp ABC sang resolver có kiểm tra semantic, scope và quan hệ kỳ.",
        "Semantic V3 cải thiện đúng kỳ và loại bỏ các wrong publications quan sát được trên bộ 812 records.",
        "Trên adaptation/dev lớn hơn, E1 đã ổn định; E2 vẫn là nút thắt và ABSTAIN còn cao.",
        "A/B/C giúp làm rõ điều kiện phát hành nhưng chưa tăng coverage; đây là giới hạn cần trình bày trung thực.",
        "Bước quyết định tiếp theo là khóa implementation và kiểm tra trên dữ liệu độc lập mới.",
    ]); p += 1
    content_slide(prs, "Tài liệu và artifacts sử dụng", "Tham chiếu", p, [
        "SGSTR_DESIGN.md và E2_DESIGN.md – thiết kế tổng thể và resolver hiện hành.",
        "SGSTR_ABC_VS_SEMANTIC_FULL_REPORT.md – so sánh 812 records.",
        "STAGE_A/B/C reports – thay đổi contract và adaptation/dev regression.",
        "E1_SCORING_AUDIT_REPORT.md và E1_OPTIMIZATION_REPORT.md – thực nghiệm trọng số, threshold và margin.",
        "Tất cả số liệu trên slide được lấy từ artifacts hiện có; không suy đoán từ Gold ngoài báo cáo đánh giá.",
    ]); p += 1
    prs.save(PPTX_OUT)


if __name__ == "__main__":
    make_assets()
    build_pptx()
    print(PPTX_OUT)

