# Kiểm chứng kết quả đã lưu

Mở PowerShell tại gốc kho. Dùng [môi trường Python](../../../docs/INSTALLATION.md) và bổ sung NumPy, SciPy, python-docx, lxml, PyMuPDF cho kiểm tra báo cáo. Dùng bản sao bộ bàn giao có tệp Word v2, các script và dữ liệu. Mọi lệnh sinh kết quả cần thư mục mới. Nếu đã nhận cả kết quả chấm lại thì bỏ qua bước sinh tương ứng. Không chạy thẳng `run_acceptance.py` vào thư mục lịch sử.

## 1. Kiểm tra SHA-256

```powershell
$m = Get-Content results/chatbot/experimental-release/MANIFEST.json -Encoding UTF8 -Raw | ConvertFrom-Json
foreach ($group in @($m.groups.acceptance.files,$m.groups.revision.files,$m.run_inputs,$m.source_reference_only,$m.pdf_present_at_review)) {
  foreach ($entry in $group.PSObject.Properties) {
    if ((Get-FileHash -LiteralPath $entry.Name -Algorithm SHA256 -ErrorAction Stop).Hash -ne $entry.Value) {throw $entry.Name}
  }
}
```

Tệp nguồn tham chiếu có thể đổi khi phát triển. Khi có sai khác, so sánh với bản bàn giao trước khi chấm. [Chỉ mục](ARTIFACT_INDEX.md) nêu mốc lưu của từng nhóm. Git có thể đổi xuống dòng khi sao chép.

## 2. Chấm lại Final v1 và RQ

Dùng bản ZIP kèm báo cáo. Nguồn lịch sử là `546600bc0fb52c91d42757ef747cb3c3c0b48942:output/sgstr_thesis/SGSTR_REVIEWER_ARTIFACT.zip`. Nếu thiếu tệp, chỉ có thể khôi phục từ bản bàn giao hoặc kho còn đối tượng Git đó. Trong bản sao sạch, chuẩn bị theo thứ tự sau.

```powershell
$w = 'output/sgstr_thesis/v2_audit'
$archive = "$w/SGSTR_REVIEWER_ARTIFACT.zip"
if ((Get-FileHash $archive).Hash -ne '3f40e83f1c58edac0e8c4091c865838d5a57d39ec7dede86774ed1bb9e079013') { throw 'Sai SHA-256' }
Expand-Archive -LiteralPath $archive -DestinationPath "$w/kit"
python -B "$w/kit/reproduce.py" --out "$w/final_replay" --bootstrap
python main.py evaluate --run-dir results/rq2/frozen-gold-20261224 --official --output-dir "$w/rq_replay"
python -X utf8 "$w/verify.py"
```

Bộ chấm Final v1 đối chiếu 18.105 bản ghi từ năm cấu hình và tính mốc Extracted từ kỳ gốc. Xem `final_replay/REPLAY_VALIDATION.json` và trạng thái LOCAL_SCORING_REPLAY_MATCH. Dữ liệu nguồn trong ZIP chỉ giữ phần ánh xạ cần cho bộ chấm. Không tái tạo OCR. `verify.py` kiểm tra bảng Word, so hai đối tượng JSON RQ đã đọc với [bản chính thức](../../rq1_rq2/final-official-20261224/), đối chiếu nhãn, chấm nhóm, thống kê 120 đối chứng ghép cặp theo câu, đếm kết quả ứng dụng và đọc XML. Kết quả ghi vào `checks.json`. Lệnh `--current-gold` dành cho đối chiếu lịch sử.

## 3. Kiểm tra thành phần trên mã phát triển

```powershell
python -B -X utf8 "$w/development.py" "$w/dev_new"
python tests/chatbot/run_questions.py --off --top-k 5 --output "$w/off_new"
python tests/chatbot/run_questions.py --top-k 5 --output "$w/top5_new"
```

Lệnh đầu nạp bộ 82 ca, dùng Demo OFF và ON, sau đó chọn nguồn thích ứng cho 81 câu. Các lệnh sau phục vụ đối chứng Top 5 nếu cần. Kiểm tra `answer`, `strict`, `classification`, `selected`, `units` theo định danh với các tệp [hồi quy](../revision/final/). Các lệnh không yêu cầu gọi mô hình. Không dùng độ trễ lần chạy mới để thay kết quả đã công bố.

## 4. Kiểm thử và bố cục

Các lệnh pytest, mô tả script và đầu ra nằm trong [biên bản](../../../output/sgstr_thesis/FINAL_REVISION_REPORT.md). Dùng [hướng dẫn demo](../../../docs/DEMO.md) để thử ứng dụng đang phát triển. [Giới hạn](LIMITATIONS.md) nêu phần chưa thể tái lập.
