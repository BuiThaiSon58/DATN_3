# Báo cáo hoàn thiện SG-STR trước khi khóa phương pháp

## 1. Phạm vi

Báo cáo tổng hợp vòng hoàn thiện contract C8 trên `adaptation/dev`. Không mở, không chạy và không sử dụng kết quả từ `adaptation/test`.

Mục tiêu không phải tối đa hóa coverage, mà là bảo đảm parent header chỉ được dùng khi phạm vi nhóm cột được xác minh độc lập và truy vết được.

## 2. Điều chỉnh đã thực hiện

### 2.1. Loại bỏ xác minh vòng tròn

Không còn tạo `expected_child_ordinals = covered_column_ordinals` chỉ từ các child mà E2 đã map thành công. C8 phân biệt:

- `expected_child_ordinals`: membership dự kiến từ cấu trúc parent/header group;
- `covered_column_ordinals`: membership quan sát được từ hình học nguồn;
- `assigned_child_ordinals`: membership E2 thực sự sử dụng.

### 2.2. Xây expected membership độc lập

Producer chỉ xác minh expected membership khi có chuỗi child headers lặp hoàn chỉnh dưới nhiều parent groups và phép gán parent gần nhất theo hình học tạo cùng một phân hoạch duy nhất. Mỗi thành phần giữ token, bbox và quy tắc xác minh nguồn.

Parent đơn lẻ, chuỗi child không hoàn chỉnh hoặc nhiều phép gán hợp lý không được tự xác nhận là đầy đủ.

### 2.3. Chuẩn hóa trạng thái C8

- `C8_NOT_APPLICABLE`: mapping chỉ dựa trên child header trực tiếp.
- `C8_PASSED`: expected membership được xác minh và khớp observed/assigned membership.
- `C8_BLOCKED`: expected membership đã xác minh nhưng observed/assigned membership thiếu, thừa hoặc mâu thuẫn.
- `C8_UNVERIFIED`: record cần parent group nhưng expected membership chưa được xác minh độc lập; không phát hành.

```text
C8_ELIGIBLE  = C8_PASSED + C8_BLOCKED + C8_UNVERIFIED
C8_EVALUATED = C8_PASSED + C8_BLOCKED
```

### 2.4. Evidence trace

Mọi mapping phát hành có `value_index`, canonical period, `source_column_ordinal`, child bbox/token trace và `header_path_id`. Hypothesis chưa xác minh được tách khỏi dữ liệu downstream.

## 3. Kiểm thử

- Unit/integrity tests: **48/48 đạt**.
- Self-check runner: **đạt**.
- Negative tests bao gồm expected membership thiếu, một parent tự xác minh, incomplete child group, parent group mâu thuẫn và direct-child mapping không cần C8.

## 4. Kết quả adaptation/dev

### 4.1. Population và quyết định

- Tổng table rows inference: **1.936**.
- Gold HUMAN_APPROVED: **1.926**; loại theo protocol: **10**.
- `KEEP_VERIFIED`: **691**; `RECONCILE`: **206**; `ABSTAIN`: **1.029**.

### 4.2. Temporal provenance

| Chỉ số | Kết quả |
|---|---:|
| Đúng trước SG-STR | 1.120/1.926 (58,15%) |
| Initial mismatches | 806 |
| Mismatch sửa đúng | 178/806 (22,08%) |
| False correction | 0 |
| Đúng sau SG-STR | 1.298/1.926 (67,39%) |
| Final mismatches | 628 |
| Net gain | +178 |

### 4.3. Empirical C8 coverage

| Trạng thái | Records |
|---|---:|
| `C8_NOT_APPLICABLE` | 1.881 |
| `C8_PASSED` | 30 |
| `C8_BLOCKED` | 0 |
| `C8_UNVERIFIED` | 25 |
| `C8_ELIGIBLE` | 55 |
| `C8_EVALUATED` | 30 |

Ở cấp parent group có 60 groups đạt và 25 groups chưa xác minh. `C8_BLOCKED=0` không có nghĩa C8 không cần thiết: 25 record được giữ `UNVERIFIED` vì thiếu expected membership độc lập.

### 4.4. Source trace

- Issued records được audit: **898**.
- Issued value mappings: **1.856**.
- Mapping thiếu value index, period, source column, child bbox hoặc header path: **0**.

## 5. So sánh với Semantic V3 trước contract C8 cuối

| Chỉ số | V3 trước | Sau C8 cuối | Thay đổi |
|---|---:|---:|---:|
| Correct period sets | 1.313 | 1.298 | -15 |
| Corrected mismatches | 193 | 178 | -15 |
| Wrong publications | 34 | 31 | -3 |
| Issuance precision | 96,31% | 96,54% | +0,23 điểm % |
| Issuance coverage | 47,87% | 46,57% | -1,30 điểm % |

Transitions: 7 `KEEP_VERIFIED → ABSTAIN`, 18 `RECONCILE → ABSTAIN`, 897 issued records giữ loại quyết định và 1.004 record tiếp tục `ABSTAIN`.

C8 ngăn 3 wrong publications nhưng giữ lại 22 correct publications. Đây là đánh đổi safety–coverage, không phải cải thiện localization hay overall accuracy.

## 6. Nhóm 25 C8_UNVERIFIED

| Nguồn | Records | Trạng thái trước gate |
|---|---:|---|
| HPG Q1/2024 hợp nhất, trang 6 | 15 | phát hành đúng |
| HPG Q4/2024 hợp nhất, trang 6 | 3 | phát hành sai |
| ABI Q3/2025, trang 23 | 2 | phát hành đúng |
| `vi_baocaotaichinh_q2_2025pdf.pdf`, trang 27 | 5 | phát hành đúng |

Các record bị từ chối do nguồn chưa cho phép xác định expected parent-group membership độc lập, không phải do Gold được dùng trong inference.

## 7. Tiếp nhận và điều chỉnh nhận xét

### Tiếp nhận

- expected membership độc lập với observed/assigned membership;
- phân biệt eligible, evaluated, blocked, passed và unverified;
- có negative tests cho C8;
- `false_correction=0` không đủ kết luận an toàn;
- báo cáo wrong publications, precision, coverage và correct publications bị chặn;
- bảo toàn source trace và nguồn gốc metadata.

### Điều chỉnh theo pipeline thực tế

- Direct-child mapping là `NOT_APPLICABLE`, không giả tạo parent group để PASS.
- Thiếu expected membership độc lập là `UNVERIFIED`, không gộp vào `BLOCKED`.
- Không mặc định parent bao phủ toàn bảng; chỉ kiểm tra group được nguồn chứng minh.
- Không đặt `wrong_publication=0` là điều kiện bắt buộc trên development. 31 wrong publications còn lại được báo cáo như giới hạn ngoài phạm vi C8.

## 8. Trạng thái trước khi khóa

Implementation là **ứng viên đủ điều kiện kỹ thuật để khóa**: contract C8 rõ, tests đạt, source trace hoàn chỉnh và trade-off đã được đo. Tuy nhiên, phương pháp **chưa được khóa trong vòng này** và `adaptation/test` **chưa được mở/chạy**.

Sau khi được chấp thuận: lưu snapshot source/config, chạy adaptation/test đúng một lần mà không sửa rule theo kết quả, rồi đánh giá cuối trên tập PDF độc lập mới.

## 9. Artifacts

- Inference: `adaptation/dev/sgstr_c8_final/`
- Decisions SHA-256: `2541ebd659edd9ec1cf3dc30c3991bf04d685fe91c28dd96f2bc72da5487c974`
- Source evidence SHA-256: `6999902861a391aefa04c0b11979afdc7f0a9191c1604d23d04f3c90ba5b9cf0`
- Chunks SHA-256: `bcfba67f8295f2ccd52d2a04cf2f8b4e435586b4db48cc5fcc1d84c143ed40e1`

Không tạo commit trong vòng này.

## 10. Kiểm tra cuối theo nhận xét trước khi khóa

Ba kiểm tra bổ sung đều đạt. Kết quả được tái lập bằng `audit_c8_pre_freeze.py` và đã khóa bằng assertion ở cấp record.

### 10.1. Đối soát 25 transition

| Transition | Records |
|---|---:|
| `KEEP_VERIFIED → ABSTAIN` | 7 |
| `RECONCILE → ABSTAIN` | 18 |
| Tổng | 25 |

- 22 publication đúng bị rút lại: 7 `KEEP_VERIFIED` vẫn giữ final period đúng vì `ABSTAIN` bảo toàn provenance ban đầu, và 15 `RECONCILE` đúng trở về provenance ban đầu sai.
- 3 publication sai bị rút lại; cả ba vẫn là final mismatch vì `ABSTAIN` không tự sửa provenance ban đầu.
- Vì vậy số final correct giảm đúng 15; không có transition mới từ `ABSTAIN` sang phát hành.
- Mỗi dòng audit chứa record ID, quyết định cũ/mới, correctness cũ/mới, trạng thái/lý do C8 và các source evidence IDs hiện có.

### 10.2. Giải thích 897 và 898 issued records

- **898** là số record được phát hành trên toàn bộ 1.936 inference rows.
- **897** là số record được phát hành trong 1.926 Gold rows có trạng thái `HUMAN_APPROVED`.
- Record chênh lệch duy nhất là `BCE_Baocaotaichinh_Q1_2025_Congtyme_p0008_table_001`: có quyết định `RECONCILE` trong inference nhưng nằm ngoài population Gold được duyệt.
- Do đó, 31 wrong publications và các metric accuracy/precision theo Gold sử dụng mẫu số issued bằng 897; source-trace audit toàn inference sử dụng 898.

### 10.3. Đồng nhất population và inputs

Hai snapshot `sgstr_stage_c` và `sgstr_c8_final` có cùng:

- 1.926 record keys thuộc Gold được duyệt;
- Gold SHA-256;
- chunks SHA-256;
- page-processing SHA-256;
- danh sách 20 PDF nguồn.

Không có thay đổi Gold, chunks, trang xử lý hay population giữa hai lần chạy. Chênh lệch 25 quyết định được quy về contract C8 cuối.

### 10.4. Xác minh expected membership độc lập

Producer không sao chép tập child columns đã được E2 gán thành `expected membership`. Tập expected được tạo từ:

1. chuỗi child header lặp lại đầy đủ;
2. thứ tự hình học của các parent;
3. phép gán nearest-parent duy nhất từ bbox child;
4. sự đồng thuận giữa phân hoạch kỳ vọng và phân hoạch hình học quan sát.

Một parent đơn lẻ, chuỗi child lặp không hoàn chỉnh, khoảng cách hình học hòa hoặc hai phân hoạch không đồng thuận đều không được tự xác minh. Kết quả audit:

- 60 parent groups `C8_PASSED` có expected/observed/assigned ordinals trùng nhau, có evidence IDs riêng và source `REPEATED_CHILD_HEADER_SEQUENCE_AND_ORDERED_PARENT_GEOMETRY`;
- 25 parent groups `C8_UNVERIFIED` giữ `expected ordinals = null`, không giả lập PASS từ assigned membership.

Kết luận: implementation tránh circular verification theo contract hiện tại. Tuy nhiên, contract chỉ chứng minh độc lập trong phạm vi mẫu repeated-child + ordered-parent geometry; các cấu trúc khác tiếp tục `UNVERIFIED` thay vì được suy đoán.

### 10.5. Artifacts kiểm tra cuối

- Script: `adaptation/audit_c8_pre_freeze.py`
- Bảng 25 transition: `adaptation/C8_FINAL_TRANSITION_AUDIT.jsonl`
- Kết quả machine-readable: `adaptation/C8_FINAL_FREEZE_CHECKS.json`

Không mở hoặc chạy `adaptation/test`, không thay đổi thuật toán và không tạo commit trong kiểm tra này.
