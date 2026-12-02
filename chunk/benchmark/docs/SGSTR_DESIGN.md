# Thiết kế tổng thể SG-STR

## Contract C8 trước khi phát hành

C8 không được tự xác minh bằng chính mapping mà E2 đã tạo. Contract cuối phân biệt:

- `expected_child_ordinals`: membership dự kiến từ cấu trúc parent/header group được xác minh độc lập;
- `covered_column_ordinals`: membership quan sát được từ hình học nguồn;
- `assigned_child_ordinals`: membership E2 thực sự dùng để phát hành period.

Expected membership chỉ được xác minh khi nguồn hỗ trợ một phân hoạch duy nhất, chẳng hạn chuỗi child header lặp đầy đủ dưới nhiều parent groups và quan hệ parent gần nhất theo hình học cho cùng kết quả. Parent đơn lẻ, chuỗi thiếu hoặc phép gán hòa được giữ `UNVERIFIED`.

Trạng thái record:

- `C8_NOT_APPLICABLE`: mapping không phụ thuộc parent group;
- `C8_PASSED`: expected, covered và assigned membership nhất quán;
- `C8_BLOCKED`: expected đã xác minh nhưng coverage/assignment sai hoặc thiếu;
- `C8_UNVERIFIED`: cần parent group nhưng expected membership chưa được xác minh độc lập; không phát hành.

```text
C8_ELIGIBLE  = C8_PASSED + C8_BLOCKED + C8_UNVERIFIED
C8_EVALUATED = C8_PASSED + C8_BLOCKED
```

Mỗi group giữ bbox, token IDs, header-path IDs, quy tắc xác minh và nguồn tạo metadata. C8 không mặc định parent bao phủ toàn bảng; chỉ kiểm tra nhóm cột được cấu trúc nguồn chứng minh thuộc parent đó.

## 1. Mục tiêu

Source-Grounded Selective Temporal Reconciliation (SG-STR) xác minh và hiệu chỉnh có chọn lọc temporal provenance của các `table_row` đã được truy hồi. Phương pháp không thay đổi giá trị số, không truy hồi thêm candidate và không dùng Gold hoặc query để suy ra kỳ. Mọi kỳ được phát hành phải truy vết được về PDF/OCR nguồn; nếu bằng chứng thiếu, không duy nhất hoặc xung đột, hệ thống trả `ABSTAIN`.

## 2. Input và output

Input inference gồm candidate đã trích xuất, PDF/OCR của đúng tài liệu và metadata nguồn cần thiết để định vị. Gold chỉ được mở sau khi inference hoàn tất.

Output cho mỗi record gồm:

- quyết định `SKIP`, `KEEP_VERIFIED`, `RECONCILE` hoặc `ABSTAIN`;
- ánh xạ `value_index -> numeric column -> header path -> canonical period`;
- bbox/token trace của dòng, giá trị và header;
- trạng thái E1/E2, kiểm tra C7/C8 và reason code;
- provenance cuối cùng. `ABSTAIN` và `SKIP` giữ nguyên provenance trích xuất.

## 3. Luồng xử lý

```text
Candidate + PDF/OCR + extracted provenance
  -> kiểm tra loại chunk
  -> E1: định vị dòng nguồn và vùng bảng
  -> E2: khôi phục value-column-header-period
  -> C8: kiểm tra phạm vi bao phủ parent header
  -> C7: kiểm tra xung đột child/parent period
  -> so sánh kỳ nguồn với extracted evidence_periods
  -> KEEP_VERIFIED / RECONCILE / ABSTAIN
```

Candidate không phải `table_row` nhận `SKIP`. Bất kỳ bước bắt buộc nào không đạt đều dẫn đến `ABSTAIN` và không phát hành mapping một phần.

## 4. E1 - Định vị dòng nguồn

E1 tìm dòng PDF tương ứng với candidate bằng các tín hiệu đã chuẩn hóa:

- độ chồng lấp và khoảng cách bbox;
- độ khớp nhãn dòng;
- độ khớp có thứ tự của dãy giá trị;
- ngữ cảnh bảng/tiêu đề.

Điểm định vị hiện hành:

```text
S = 0.25 B + 0.30 L + 0.40 V + 0.05 T
```

`B` là tín hiệu hình học, `L` là row-label match, `V` là ordered-value match và `T` là table/context match. Đây là cấu hình phương pháp hiện hành, không phải trọng số đã chứng minh tối ưu phổ quát. E1 chỉ phát hành nguồn khi ứng viên đầu đạt ngưỡng, mapping giá trị đạt điều kiện và khoảng cách với ứng viên cạnh tranh đủ rõ. E1 lưu bbox dòng, vùng bảng, candidate scores và reason code để audit.

## 5. E2 - Khôi phục temporal provenance

E2 nhận dòng và vùng bảng đã được E1 khóa. Nó thực hiện:

1. xác định các cột số từ hình học của giá trị;
2. ánh xạ từng `value_index` tới đúng cột;
3. thu thập child header, parent header và table/page context;
4. tạo header path có phạm vi: `Table -> Parent -> Child -> Numeric column`;
5. phân giải semantic `POINT_IN_TIME` hoặc `RANGE` từ bằng chứng nguồn;
6. chuẩn hóa canonical period và hoàn tất toàn record theo chính sách atomic.

Chi tiết resolver, evidence hierarchy và reason-code contract nằm trong [E2_DESIGN.md](E2_DESIGN.md).

## 6. C8 - Parent-group coverage

C8 ngăn parent header bị mở rộng sang các cột không được bbox hoặc cấu trúc bảng hỗ trợ. Parent chỉ chi phối nhóm child columns được xác minh. Nếu bảng có parent group thiếu, đứt quãng hoặc không xác định được span duy nhất, hệ thống trả `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)`.

## 7. C7 - Xung đột temporal semantics

C7 ngăn một parent header yếu hoặc phát hiện không đầy đủ ghi đè child period có ngữ nghĩa rõ. Khi child và parent tạo hai kỳ khác nhau, hệ thống chỉ sửa nếu có bằng chứng cấu trúc đủ mạnh chứng minh child parse sai. Nếu không phân giải được, hệ thống trả `ABSTAIN` thay vì tự ưu tiên parent.

## 8. Decision policy

- `KEEP_VERIFIED`: E1/E2/C7/C8 đạt và period set nguồn khớp extracted provenance.
- `RECONCILE`: E1/E2/C7/C8 đạt, mapping nguồn đầy đủ và duy nhất, nhưng period set nguồn khác extracted provenance.
- `ABSTAIN`: thiếu nguồn đáng tin cậy, mapping chưa đầy đủ, semantic/scope xung đột hoặc safety constraint không đạt.
- `SKIP`: record không thuộc phạm vi `table_row`.

`RECONCILE` chỉ cập nhật temporal provenance. Nó không sửa số, row label, company, scope hoặc nội dung candidate.

## 9. Nguyên tắc an toàn và chống leakage

- Không dùng query period để gán ngược cho candidate.
- Không dùng Gold, output cũ hay prediction phương pháp khác trong inference.
- Reporting context chỉ được dùng khi chứng minh được applicability tới đúng table/statement scope.
- Không broadcast parent/duration cue ngoài phạm vi hình học đã xác minh.
- Không để partial hypothesis trong trường downstream đọc như period đã phát hành.
- Mọi mapping phát hành phải có source trace và vượt qua C7/C8.

## 10. Tái lập

Runner chính:

```powershell
python chunk/benchmark/scripts/sgstr_relative/run_relative_sgstr.py `
  --output-dir <output> `
  --e2-change-level SEMANTIC_V3
```

Evaluator chỉ mở Gold sau inference:

```powershell
python chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py `
  --inference-dir <output> `
  --output-dir <evaluation>
```

Kết quả so sánh hiện hành nằm trong `results/development/sgstr_comparison/`.
