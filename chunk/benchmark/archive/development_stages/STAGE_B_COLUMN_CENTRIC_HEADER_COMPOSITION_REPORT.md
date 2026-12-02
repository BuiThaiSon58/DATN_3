# SG-STR — Báo cáo Giai đoạn B: Column-Centric Header Composition

## 1. Mục tiêu và phạm vi

Giai đoạn B thay thế việc xem toàn bộ OCR line là một parent header bằng composition dựa trên temporal token span và hình học từng cột. Giai đoạn này giữ nguyên E1, semantic resolver, C7/C8, Gold và candidate population. Adaptation/test không được chạy.

## 2. Thay đổi đã triển khai

- Mỗi OCR line trong vùng bảng được tách thành các temporal cue spans không chồng lấn.
- Span bị ngắt tại khoảng cách hình học lớn, tránh ghép hai nhóm header xa nhau thành một cue.
- Mỗi span lưu `bbox`, danh sách `token_ids`, `semantic` và rule tạo span.
- Parent candidate chỉ được liên kết với child column nếu tâm child nằm trong phạm vi hình học của span với tolerance hữu hạn.
- Header path lưu `expected_child_ordinals`, `covered_column_ordinals` và token trace.
- Khi không có word geometry, hệ thống giữ fallback cũ nhưng ghi rõ `LEGACY_SOURCE_LINE_FALLBACK`; fallback không được giả làm token-grounded proof.

Luồng mới:

`OCR words → temporal spans → span bbox → covered child columns → Table/Parent/Child/Column path`

## 3. Kiểm thử

- Unit tests: **42/42 PASS**.
- Test mới xác minh một OCR line chứa hai cue tách biệt được chia thành hai spans riêng, có bbox không chồng lấn và token trace đầy đủ.
- Canonical period, E1 và frozen inputs không bị sửa.

## 4. Kết quả adaptation-dev

Population: 1.926 Gold records đã phê duyệt, 20 PDF adaptation-dev.

| Metric | Stage A | Stage B |
|---|---:|---:|
| Corrected mismatches | 193/806 | 193/806 |
| Final correct | 1.313/1.926 | 1.313/1.926 |
| Final accuracy | 68,17% | 68,17% |
| ABSTAIN | 1.004 | 1.004 |
| KEEP_VERIFIED | 698 | 698 |
| RECONCILE | 224 | 224 |
| False corrections | 0 | 0 |

Decision SHA-256 không đổi: `d7e67d1947a37f8695b9e148e17d48347bd1414212ccbd927fe45de048479b56`.

Source evidence SHA-256 đổi từ Stage A sang `37fa916e87a59312532d43df1db3286f72cd716b9795e031f1cc2e91e8a1018d`, phản ánh thay đổi trace/composition.

## 5. Structural audit

- Có **322 parent header paths** trong output Stage B.
- Cả **322/322** paths sử dụng rule `UNIQUE_COLUMN_SCOPED_TEMPORAL_SPAN_COVERS_CHILD_CENTER`.
- Cả **322/322** paths có token trace, thay vì dựa vào toàn bộ OCR line.

## 6. Diễn giải kết quả

Stage B đạt mục tiêu cấu trúc: parent proof đã chuyển từ line-level sang token/span-level và có thể truy vết theo cột. Tuy nhiên, thay đổi này chưa làm đổi quyết định hoặc accuracy.

Điều này có hai ý nghĩa:

1. Các 322 parent paths đang được dùng vốn có span hình học tương thích với phép gán cũ; cải thiện chủ yếu nằm ở chất lượng proof và khả năng audit.
2. Nhóm `HEADER_CONTEXT_INCOMPLETE` chưa được phục hồi chỉ bằng cách tách span. Nhiều record không tạo được parent path hoàn chỉnh hoặc thiếu group membership, chứ không chỉ bị gộp sai cả OCR line.

Vì vậy, bước tiếp theo phải là Giai đoạn C: dùng `expected_child_ordinals` và parent-group membership để kiểm tra đầy đủ phạm vi, thay vì chỉ kiểm tra tính liên tục của những child đã tình cờ được gán.

## 7. Artifacts

- Code: `chunk/benchmark/scripts/sgstr_relative/run_relative_sgstr.py`
- Tests: `chunk/benchmark/tests/test_e2_scoped_temporal_resolver.py`
- Inference/evaluation: `adaptation/dev/sgstr_stage_b/`

Không commit và không chạy adaptation/test.
