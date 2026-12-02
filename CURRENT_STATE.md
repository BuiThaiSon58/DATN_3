# CURRENT_STATE.md

**Dự án:** Đồ án tốt nghiệp
**Ngày ghi nhận trạng thái:** 2026-12-02
**Phiên bản trạng thái:** 2.4

> Tệp này phản ánh trạng thái thực hiện hiện tại, không thay thế MASTER_CONTEXT hoặc DECISION_LOG.
> Phiên bản 2.4 bổ sung trạng thái SG-STR trước đánh giá Final. Phần lịch sử RQ1/RQ2 bên dưới giữ mốc và số liệu của từng lượt nghiên cứu.
> “Dữ liệu chuẩn” chỉ dữ liệu Gold đã được kiểm tra; “dữ liệu trích xuất” chỉ dữ liệu Extracted từ hệ thống tự động; “thông tin nguồn gốc” tương ứng với provenance. Các tên trường, mã trạng thái, tên phương pháp và đường dẫn được giữ nguyên để đối chiếu với mã nguồn.

---

## Trạng thái SG-STR trước Final — 2026-12-02

**Final v1 chưa chạy inference và chưa chấm điểm. Final v2 cũng chưa chạy inference.** Hai tập đã đóng băng và đang chờ phê duyệt bắt đầu đánh giá Final.

- **Method Freeze:** `METHOD_FREEZE_VERIFIED`. SG-STR v1.1 là phương pháp đề xuất theo quyết định nghiên cứu hậu kiểm trên Adaptation. SG-STR v1.0 là đối chứng phiên bản. Phase 3 giữ kết luận lịch sử `RETAIN_V1_0` và các hạn chế A05/A07. [Method Freeze Manifest](chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json)
- **Thiết kế khóa luận:** B0 Extracted, B1 Rule-Based (ABC), B2 SG-STR v1.0, A1 Semantic V3, A2 SG-STR Pre-HSV, M SG-STR v1.1. E1–E3 dùng chung một đợt chạy. E4 so sánh độ nhạy OCR trên các dòng ghép cặp. [Thiết kế thực nghiệm](chunk/benchmark/results/thesis_results/EXPERIMENTAL_DESIGN.md)
- **Development và Adaptation:** Đã chạy và chấm sáu cấu hình, với Extracted được tính từ đầu vào gốc. Các số dưới đây là micro PS-EM và VPM-EM, trùng nhau trong từng hàng. Adaptation dùng Gold revision 124.

| Phạm vi | Dòng đủ điều kiện | SG-STR v1.0 | SG-STR v1.1 |
|---|---:|---:|---:|
| Development | 812 | 90,76% | 90,02% |
| Adaptation gộp dev/test | 2.923 | 68,90% | 73,14% |
| Adaptation test | 997 | 71,82% | 84,25% |

- **Kết quả khóa luận:** Biểu đồ, bảng và checksum nguồn nằm trong [thesis_results](chunk/benchmark/results/thesis_results/). Các lượt comparison gốc giữ kết quả chấm và manifest trỏ đến biểu đồ trong thư mục này.
- **Final v1:** `FINAL_GOLD_V1_FROZEN`. Đánh giá chính trên 3.621 dòng đủ điều kiện, 48 dòng loại trừ. Gold SHA-256 `777beae49ad724e7fd8de429544c7c1de02ab3a1287daa43286395cc1300981e`. [Final v1 Freeze Manifest](chunk/benchmark/data/final_test/freeze/FINAL_GOLD_V1_FREEZE_MANIFEST.json)
- **Final v2:** `FINAL_GOLD_V2_FROZEN`. Đánh giá độ nhạy OCR với 3.686 dòng đủ điều kiện, 48 dòng loại trừ và 3.601 dòng đủ điều kiện ghép cặp với v1. [Final v2 Freeze Manifest](chunk/benchmark/data/final_test_v2/freeze/FINAL_V2_FREEZE_MANIFEST.json)
- **Workspace và Git:** Đã dọn cache và tệp nháp KDH. Bảy nhóm evidence trùng đã được hợp nhất bằng hard link, giữ nguyên đường dẫn benchmark. Development dùng 59 JSON geometry đã đăng ký trên 59 trang. Còn 10 JSON ngoài registry đang giữ tại chỗ. `.gitignore` chặn PDF mới. Tại thời điểm kiểm tra, Git vẫn theo dõi 41 PDF cũ và chưa có commit mới chờ push.

## 1. Trạng thái RQ1/RQ2 ở mốc 2026-11-02

RQ1a/RQ1b đã hoàn tất chạy và phân tích. RQ1c đã hoàn tất chuỗi khảo sát, triển khai SG-STR và hai baseline, full inference Gold-blind, Gold evaluation, pair-impact/ranking evaluation và ablation an toàn trên frozen benchmark hiện tại. Chưa có holdout PDF độc lập nên chưa thể khẳng định khả năng khái quát. Yêu cầu thông tin của truy vấn và các trường hợp loại trừ ngữ nghĩa trong RQ2 đã được người dùng phê duyệt và chốt cố định. Kiểm tra trực tiếp đến ngày 2026-10-28 cho thấy 4.650/4.650 cặp RQ2 đã có nhãn và 155/155 đơn vị đã nhập lựa chọn nhóm hỗ trợ; không còn `NEEDS_REVIEW` hoặc `human_support_sets=null`. Đây vẫn là dữ liệu annotation chưa freeze thành Gold hỗ trợ cuối cùng; K, đánh giá RQ2, kiểm tra bản phát hành và viết khóa luận chưa hoàn tất.

- 841/841 bản ghi thông tin nguồn gốc ứng viên và 2610/2610 bản ghi mức độ liên quan có trạng thái ANNOTATED.
- Gold Evidence có 87 bản ghi, 97 cặp truy vấn–đoạn liên quan, 65 truy vấn có ít nhất một đoạn liên quan trong tập ứng viên và 22 truy vấn không có.
- Hard Gold, Soft Gold và đánh giá đã chạy xong trên v2 có mã băm được ghim; lần chạy đó không truy hồi hoặc chia đoạn lại.
- Hoàn tất ở đây nghĩa là ghép dữ liệu, kiểm tra khi chạy và thí nghiệm được ghi nhận đều thành công; không có nghĩa mọi trình kiểm tra độc lập đều đã đạt hoặc nghiên cứu đã được nghiệm thu cuối cùng.
- Trình kiểm tra truy vấn độc lập đã chấp nhận tập con trường bắt buộc được gán nhãn rõ ràng: 87 truy vấn PASS, 0 cảnh báo. Đã bỏ quy tắc cũ buộc năm trường theo mã truy vấn; không đổi truy vấn, bộ so khớp hoặc xếp hạng (mục 23).
- Đã xem chẩn đoán từng truy vấn và các trường hợp đại diện; có 10 hình RQ1a dạng PNG/PDF.
- Đã hoàn tất kết quả Hard/Soft Extracted của RQ1b, đánh giá kết hợp và bản kê lần chạy. Cấu hình được ghi đè trong bộ nhớ, không sửa `config.py`.
- Bộ kết quả phân tích lỗi RQ1b hậu nghiệm riêng gồm đối chiếu đoạn duy nhất, tác động lên cặp Gold, chuyển đổi kết quả truy vấn, trường hợp đại diện và kiểm định thống kê. Nó không được dùng để truy hồi hoặc xếp hạng. Bộ `rq1b_error_analysis_v2` đã chuẩn hóa diễn đạt/cấu trúc dữ liệu, kiểm tra và chốt ở cấp bộ kết quả (mục 18, 37, 38).
- Sáu cặp hình PNG/PDF phân tích lỗi RQ1b được tạo từ bộ kết quả đã kiểm tra, không sửa đầu vào.
- RQ1c chạy trên cùng 841 candidates: 345 `table_row`, 496 `text`. SG-STR sửa đúng 37/92 table temporal mismatches, không ghi nhận false correction sau hai kiểm tra an toàn; Hard MRR trên 65 candidate-answerable queries tăng từ 0,606923 lên 0,706923. Chi tiết và giới hạn ở mục 43.
- Yêu cầu RQ2 v1: 81/81 truy vấn đủ điều kiện HUMAN_APPROVED, 155 đơn vị bằng chứng, sáu HUMAN_APPROVED_EXCLUSION; toàn bộ 87 truy vấn RQ1 được giữ nguyên. Chốt yêu cầu không đồng nghĩa xác nhận số liệu OCR hoặc xác lập đoạn hỗ trợ.
- Dữ liệu chuẩn: `data/gold/rq1/` và các tệp cấp đầu trong `data/gold/rq2/`. Quy tắc RQ2 ở `data/gold/rq2/rules/`, tệp đang gán nhãn ở `data/gold/rq2/support_annotation/`; không tự coi các tệp làm việc là Gold cuối. Phần `audit_trail/` đã được dọn theo yêu cầu người dùng; `data/output/rq2/metrics_foundation/` chỉ chứa đặc tả, mã/test nền tảng, chưa có kết quả benchmark chính thức.
- Tiếp theo: xây dựng tập PDF độc lập và quy trình tối ưu trọng số/threshold không rò rỉ Gold cho RQ1c; đồng thời kiểm tra độc lập lần hai cho temporal source-eligibility draft, rà soát toàn bộ annotation và freeze RQ2. Chốt K trước khi đánh giá. Cần rà soát bản phát hành và viết Kết quả/Thảo luận; người dùng tự commit/push thủ công. Chi tiết ở mục 42–44.

---

## 2. Hướng khóa luận hiện tại

```text
PDF
→ OCR / phân tích tài liệu
→ trích xuất thông tin nguồn gốc
→ chuẩn hóa thông tin nguồn gốc
→ tạo ứng viên bằng BM25
→ hiệu chỉnh kỳ có chọn lọc dựa trên PDF nguồn
→ xếp hạng có xét thông tin nguồn gốc
→ đánh giá độ đầy đủ của bằng chứng
```

Đang triển khai:

```text
RQ1a
RQ1b
RQ1c
RQ2
```

RQ3 là phần tùy chọn:

```text
OPTIONAL
```

---

## 3. Tập truy vấn hiện tại

Tổng số: 87 truy vấn.

Nguồn truy vấn:

```text
data/queries/queries.jsonl
```

SHA256 được ghi nhận gần nhất:

```text
970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc
```

Hai truy vấn thay đổi so với phiên bản đã chốt trước đó:

```text
Q070
Q084
```

85 truy vấn còn lại không thay đổi trong đối chiếu v1→v2.

---

## 4. Phiên bản hiện tại của Q070

Nội dung:

```text
Theo thuyết minh BCTC riêng giữa niên độ Q1/2025 của VNM,
chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?
```

Thông tin nguồn gốc chuẩn của truy vấn:

```text
company = VNM

reporting_period =
type: QUARTER
label: 2025-Q1
start: 2025-01-01
end: 2025-03-31

evidence_periods = []

scope = SEPARATE
statement_type = NOTES
```

Các trường bắt buộc hiện tại (`required_fields`):

```text
company
reporting_period
scope
statement_type
```

Lý do: Q1/2025 xác định báo cáo nguồn; bản thân thông tin về chính sách kế toán không gắn riêng với một kỳ.

---

## 5. Phiên bản hiện tại của Q084

Nội dung:

```text
Theo thuyết minh BCTC hợp nhất giữa niên độ Q2/2026 của VNM,
chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?
```

Thông tin nguồn gốc chuẩn của truy vấn:

```text
company = VNM

reporting_period =
type: QUARTER
label: 2026-Q2
start: 2026-04-01
end: 2026-06-30

evidence_periods = []

scope = CONSOLIDATED
statement_type = NOTES
```

Các trường bắt buộc hiện tại (`required_fields`):

```text
company
reporting_period
scope
statement_type
```

Lý do: Q2/2026 xác định báo cáo nguồn; bản thân thông tin về chính sách hàng tồn kho không gắn riêng với một kỳ.

---

## 6. Tập ứng viên v1 — Lịch sử

Tập lịch sử gồm 87 truy vấn, 30 ứng viên/truy vấn, 2610 cặp và 842 đoạn duy nhất.

Tệp:

```text
data/output/rq1/shared/v1/query_candidates.jsonl
```

SHA256 lịch sử:

```text
2b26508cbbdfc5510e82042c685a4b0d0bdfbfc1826ad004c9a5f13ce8cb8ca5
```

Tệp khóa lịch sử:

```text
data/output/rq1/shared/v1/query_candidates.lock.json
```

SHA256 của tệp khóa:

```text
d809c9cd7c9f60a21f3fbeacfed08d1146e634a823a6d395e95ba5217f938e5c
```

Tập này không còn là bộ dữ liệu đánh giá cuối cùng vì nội dung Q070/Q084 đã thay đổi.

---

## 7. Tập ứng viên v2 — Bộ dữ liệu đánh giá đang sử dụng

Phiên bản: `rq1a_pool_v2_q070_q084_semantic_fix`.

Có 87 truy vấn, 30 ứng viên/truy vấn, 2610 cặp truy vấn–ứng viên, 841 đoạn ứng viên duy nhất và 0 cặp trùng lặp.

Tập ứng viên: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`

SHA256:

```text
52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f
```

Tệp khóa: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`

SHA256:

```text
3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be
```

Hai mã băm được ghim trong cấu hình hiện tại. Tập ứng viên/tệp khóa đã chốt và được dùng trong lần chạy v2 hoàn tất; điều này khác với việc thông qua toàn bộ kiểm tra dữ liệu và khả năng tái lập.

Mã băm v2 ban đầu, trước khi sửa thông tin truy vấn nhúng được người dùng phê duyệt:

- Tập ứng viên: `4a10993d03d2f943660a6c60a6e86ba805e8018231ff9d38745a9ae48124726b`.
- Tệp khóa: `216c24dc779d78887f4a995b73507a9232e0f5f66e52f67ff34f4e93dce42d9e`.

Chỉ truy hồi lại Q070/Q084; danh sách ứng viên của 85 truy vấn khác được sao chép nguyên trạng.

| Truy vấn | Cặp giữ lại | Cặp thêm | Cặp bỏ |
|---|---:|---:|---:|
| Q070 | 19 | 11 | 11 |
| Q084 | 20 | 10 | 10 |

Toàn tập: giữ 2589 cặp, thêm 21, bỏ 21; giữ 838 đoạn, thêm 3, bỏ 4. Thay đổi thứ hạng của ứng viên giữ lại không tạo thành cặp mới.

Các trường `migration_status=READY_FOR_DELTA_AUDIT`, `annotation_migrated=false`, `benchmark_ready_for_experiments=false` trong tệp khóa chuyển đổi ghi trạng thái lúc tạo, không phải trạng thái hoàn tất hiện tại. Không ghi đè các tệp này khi cập nhật tài liệu; đọc trạng thái hoàn tất và tệp gán nhãn thực tế riêng.

---

## 8. Chuyển đổi thông tin nguồn gốc chuẩn của ứng viên — Hoàn tất

Tệp chuẩn: `data/gold/rq1/candidate_provenance.jsonl`.

SHA256 hiện tại:

```text
772a8449450307dfb64cafeb75f1638688a52ce889aeb34d2b8ddb7ef6156085
```

Đã kiểm tra: 841 bản ghi duy nhất, 841 ANNOTATED; không còn UNANNOTATED / NEEDS_REVIEW / NEED_FIX / NEEDS_PDF_CHECK. Đủ trạng thái gán nhãn không chứng minh đã có một lượt kiểm tra PDF mới toàn diện.

v1 lịch sử: 842 bản ghi, 842 ANNOTATED; mã băm `8378f5505cc0a3b747c0e0c156d99c0e27ba991381763d7b220f9992ab9aafae`. Đã tái sử dụng 838 nhãn nguồn gốc nội tại sau kiểm tra nguồn và thêm ba bản ghi mới được rà soát:

```text
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0019_text_003
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0027_text_005
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0030_text_001
```

Bốn bản ghi cũ bị loại khỏi tập đang dùng, không bị xóa khỏi bản sao lưu. `appears_in_queries` được đồng bộ với v2. Giữ nguyên các trường nguồn trong dữ liệu chuẩn và thông tin nguồn gốc máy trích xuất của ứng viên.

---

## 9. Thông tin nguồn gốc chuẩn được chấp nhận cho ba đoạn mới

### Đoạn 1

```text
chunk_id:
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0019_text_003

company = VNM
reporting_period = 2025-Q1
evidence_periods = []
scope = SEPARATE
statement_type = NOTES
```

Nội dung quan sát được là diễn giải chính sách kế toán liên quan đến đầu tư. Bản thân đoạn diễn giải không đòi hỏi kỳ bằng chứng.

### Đoạn 2

```text
chunk_id:
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0027_text_005

company = VNM
reporting_period = 2026-Q2
evidence_periods = []
scope = CONSOLIDATED
statement_type = NOTES
```

Nội dung quan sát được là diễn giải về suy giảm giá trị đầu tư/chính sách kế toán.

### Đoạn 3

```text
chunk_id:
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0030_text_001

company = VNM
reporting_period = 2026-Q2
evidence_periods = []
scope = CONSOLIDATED
statement_type = NOTES
```

Nội dung liên quan đến chính sách kế toán/phân bổ nhãn hiệu. “3 năm” là tham số thời gian sử dụng hữu ích, không phải kỳ bằng chứng.

Các nhãn do người dùng cung cấp/rà soát, được kiểm tra theo cấu trúc dữ liệu và nội dung đoạn rồi ghép vào tệp chuẩn. Cả ba có trạng thái ANNOTATED; không sửa văn bản nguồn hoặc ngữ cảnh máy trích xuất.

---

## 10. Chuyển đổi nhãn mức độ liên quan — Hoàn tất

Tệp chuẩn: `data/gold/rq1/candidate_annotations.jsonl`.

SHA256 hiện tại:

```text
d28e61c623a8920ca6d9c9e742f148d8afa436c5e2c6b0133ac7704a615cf05c
```

Đã kiểm tra: 2610 cặp truy vấn–đoạn duy nhất, tất cả ANNOTATED, thành viên khớp chính xác v2; 97 cặp liên quan và 2513 cặp không liên quan. 65 truy vấn có ít nhất một cặp liên quan, 22 truy vấn không có trong tập ứng viên.

- Giữ 2550 nhãn cho các truy vấn không đổi.
- Rà soát và nhập toàn bộ 60 cặp Q070/Q084: 2 liên quan, 58 không liên quan.
- Với truy vấn đã đổi, chỉ giữ nguyên mã ứng viên không đủ để chấp nhận tái sử dụng nhãn liên quan.

v1 lịch sử: 2610 ANNOTATED, 97 cặp liên quan, 64 truy vấn có bằng chứng trong tập / 23 truy vấn không có. Mã băm cũ: `cec91f5087813eac6732dcc4585d8b9faa3714ad1092584f4c014393dc7cadcc`.

Đã hoàn tất 60 bản ghi tạm và kiểm tra việc nhập vào dữ liệu chuẩn. Xóa tệp tạm trong đợt dọn dẹp 2026-09-16 sau đối chiếu với bản ghi chuẩn (mục 35); điều này không khẳng định thay đổi đã được ghi thành bản Git.

---

## 11. Kết quả rà soát hiện tại của Q070

Ứng viên trả lời trực tiếp được xác định trong phiên rà soát:

```text
VNM_Baocaotaichinh_Q1_2025_Soatxet_Congtyme_p0020_text_001
```

Thứ hạng BM25 trong v2:

```text
3
```

Nội dung có mục:

```text
5. Hàng tồn kho
```

Mô tả giá trị thấp hơn giữa giá gốc và giá trị thuần có thể thực hiện được; tính giá theo bình quân gia quyền; chi phí đưa hàng tồn kho đến vị trí/trạng thái hiện tại.

Kết luận: `relevance = 1` đã được xác nhận. Các ứng viên Top-30 còn lại không được coi là bằng chứng trả lời trực tiếp.

Đã kiểm tra việc nhập vào tệp chuẩn; 29 ứng viên khác có `relevance=0`. Trạng thái ghi bản Git là vấn đề riêng.

---

## 12. Kết quả rà soát hiện tại của Q084

Ứng viên trả lời trực tiếp được xác định trong phiên rà soát:

```text
VNM_Baocaotaichinh_Q2_2026_Soatxet_Hopnhat_p0028_text_003
```

Thứ hạng BM25 trong v2:

```text
22
```

Nội dung có mục:

```text
6. Hàng tồn kho
```

Mô tả giá trị thấp hơn giữa giá gốc và giá trị thuần có thể thực hiện được; tính giá theo bình quân gia quyền.

Kết luận: `relevance = 1` đã được xác nhận. Các ứng viên Top-30 còn lại không được coi là bằng chứng trả lời trực tiếp.

Đã kiểm tra việc nhập vào tệp chuẩn; 29 ứng viên khác có `relevance=0`. Trạng thái ghi bản Git là vấn đề riêng.

---

## 13. Quy tắc gán nhãn hiện tại

1. Thông tin nguồn gốc chuẩn của ứng viên là thuộc tính nội tại của `chunk_id`.
2. Không điều chỉnh thông tin nguồn gốc chuẩn của ứng viên theo truy vấn.
3. Mức độ liên quan thuộc từng cặp `(query_id, chunk_id)`.
4. `appears_in_queries` chỉ là thông tin phục vụ truy vết.
5. Tập ứng viên đã chốt là nguồn xác định ánh xạ truy vấn ↔ ứng viên.
6. Chỉ tái sử dụng nhãn nguồn gốc khi danh tính nguồn/nội dung không đổi.
7. Chỉ tái sử dụng nhãn liên quan khi ngữ nghĩa truy vấn và nội dung ứng viên không đổi.
8. Không sửa thông tin nguồn gốc máy trích xuất bằng dữ liệu chuẩn.
9. Chỉ yêu cầu PDF khi văn bản/bố cục không đủ.
10. `NOTES` không mặc nhiên có nghĩa `evidence_periods=[]`.
11. Chỉ yêu cầu `evidence_periods` khi định danh thời gian quan trọng đối với thông tin trả lời.
12. Kỳ báo cáo có thể xác định nguồn mà không trở thành kỳ bằng chứng.
13. POINT_IN_TIME ≠ RANGE.
14. Giá trị tài chính phải có định danh hàng + cột + giá trị.

---

## 14. Thiết kế truy hồi hiện tại

Bộ truy hồi bước đầu: BM25. Số ứng viên Top-N: 30.

Tham số BM25 được kiểm tra gần nhất:

```text
k1 = 1.5
b = 0.75
```

Nội dung có thể tìm kiếm:

```text
text
row_label
table_title
section
```

Luồng thí nghiệm kiểm soát:

```text
BM25 Top-30
→ chốt cố định
→ phương pháp cơ sở / Hard / Soft
```

Truy hồi biểu diễn đặc và truy hồi kết hợp chưa được sử dụng trong bộ đánh giá RQ1 hiện tại.

---

## 15. Quy tắc xác định khi nào phải truy hồi lại

Phải truy hồi lại hoặc xây dựng tập ứng viên tương thích nếu thay đổi:

- Nội dung truy vấn.
- Kho ngữ liệu.
- Nội dung được tìm kiếm.
- Bộ tách từ.
- Cấu hình BM25.

Không cần truy hồi BM25 lại nếu chỉ thay đổi:

- Thông tin nguồn gốc chuẩn của truy vấn.
- `required_fields`.
- Thông tin mô tả gán nhãn.

Đồng bộ thông tin mô tả không cho phép thay đổi mã ứng viên, thứ hạng hoặc điểm số.

---

## 16. Trạng thái RQ1a — Đã hoàn tất lần chạy v2

Các phương pháp: BM25 cơ sở đã chốt, Hard Gold, Soft Gold.

Hard yêu cầu mọi trường bắt buộc có điểm khớp bằng 1, không có cơ chế dùng thay thế, giữ thứ tự tương đối BM25.

Soft dùng điểm BM25 chuẩn hóa min–max cộng điểm nguồn gốc có trọng số; lambda=0.5; năm trọng số cấu hình bằng 1.0, chỉ lấy trung bình các trường bắt buộc. Không sử dụng điểm độ tin cậy.

Đã kiểm tra lần chạy: 87 truy vấn, 2610 cặp đầu vào; Hard giữ 413, Soft xếp hạng 2610; kiểm tra cùng thông tin PASS; không chạy chia đoạn/truy hồi; không đổi nhãn nguồn gốc/mức độ liên quan chuẩn; giữ kết quả v1 lịch sử.

Tệp đầu ra:

```text
data/output/rq1/rq1a/v2/hard_filtering_gold.jsonl
data/output/rq1/rq1a/v2/soft_reranking_gold.jsonl
data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json
data/output/rq1/rq1a/v2/evaluation/per_query_metrics.jsonl
data/output/rq1/rq1a/v2/evaluation/hard_diagnostics.json
data/output/rq1/rq1a/v2/evaluation/soft_diagnostics.json
```

Thời gian sửa tệp quan sát được theo giờ địa phương Asia/Saigon: Hard 2026-09-15 21:58:38; Soft 21:58:38; đánh giá 21:58:40. Đây là thời gian sửa tệp, không phải bản kê đầy đủ lần chạy.

### Toàn bộ 87 truy vấn

| Phương pháp | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.425990132727 | 0.369568321836 | 0.356321839080 | 0.528735632184 | 0.440613026820 |
| Hard Gold | 0.674233716475 | 0.671566279879 | 0.632183908046 | 0.735632183908 | 0.724137931034 |
| Soft Gold | 0.559966661691 | 0.550697746376 | 0.459770114943 | 0.712643678161 | 0.664750957854 |

### Tập con cố định 65 truy vấn có bằng chứng trong tập ứng viên

| Phương pháp | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.570171408419 | 0.494652984612 | 0.476923076923 | 0.707692307692 | 0.589743589744 |
| Hard Gold | 0.902435897436 | 0.898865636146 | 0.846153846154 | 0.984615384615 | 0.969230769231 |
| Soft Gold | 0.749493839494 | 0.737087752842 | 0.615384615385 | 0.953846153846 | 0.889743589744 |

Nguồn: `data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json` thực tế. Đây là kết quả quan sát trong chế độ Gold, không phải bằng chứng ưu thế thống kê hoặc khả năng chống chịu lỗi của chế độ Extracted. `metric_degradation={}` vì chưa đưa các lần chạy Extracted vào tệp này. So sánh v1 và v2 không phải thí nghiệm loại bỏ thành phần có kiểm soát đối với bộ so khớp, vì phiên bản truy vấn/tập ứng viên/nhãn đã thay đổi.

---

## 17. Chỉ số RQ1a lịch sử — Không còn dùng làm kết quả cuối

Không sử dụng các kết quả lịch sử dưới đây làm kết quả cuối khóa luận.

### Toàn bộ 87 truy vấn — Trước v2

```text
BM25
MRR       0.424509812281
nDCG@5    0.366856461176
Hit@1     0.356321839080
Hit@5     0.528735632184
Recall@5  0.434865900383
```

```text
Hard Gold
MRR       0.637452107280
nDCG@5    0.632636937267
Hit@1     0.597701149425
Hit@5     0.689655172414
Recall@5  0.678160919540
```

```text
Soft Gold
MRR       0.549703935911
nDCG@5    0.544074727117
Hit@1     0.448275862069
Hit@5     0.712643678161
Recall@5  0.664750957854
```

Tập con có bằng chứng trong ứng viên ở v1 có 64 truy vấn; 23 truy vấn không có bằng chứng trong tập.

Đây chỉ là số lượng v1 lịch sử. v2 tính lại có 65 truy vấn có bằng chứng / 22 truy vấn không có (mục 16); không trộn các tập con.

---

## 18. Trạng thái RQ1b hiện tại

RQ1b tái sử dụng cùng truy vấn, Top-30 đã chốt, nhãn liên quan chuẩn, Gold Evidence, `required_fields`, bộ so khớp, lambda và trọng số.

Khác biệt duy nhất: thông tin nguồn gốc ứng viên chuyển từ Gold sang Extracted. Đã triển khai xây dựng thông tin trích xuất từ các nguồn:

```text
company
← document_metadata

reporting_period
← reporting_period_detail / metadata

scope
← document_metadata

evidence_periods
← context.evidence_periods

statement_type
← context.statement_type
```

Không dùng Gold khi thiếu dữ liệu, không sửa thủ công bằng Gold. Điểm độ tin cậy không được dùng trong cách tính điểm Soft hiện tại.

Đã hoàn tất lần chạy cuối Hard Extracted, Soft Extracted, đánh giá RQ1b kết hợp, bản kê lần chạy, bộ kết quả phân tích lỗi xác định v2 đã chuẩn hóa diễn đạt/cấu trúc dữ liệu, và kiểm định ghép cặp với nhãn báo cáo cuối đã kiểm tra. Chưa viết phần Kết quả/Thảo luận khóa luận.

Đường dẫn hiện tại:

```text
data/output/rq1/rq1b/v2/hard_filtering_extracted.jsonl
data/output/rq1/rq1b/v2/soft_reranking_extracted.jsonl
data/output/rq1/rq1b/v2/evaluation/
data/output/rq1/rq1b/v2/rq1b_run_manifest.json
data/output/rq1/rq1b/v2/error_analysis/
```

Kiểm tra lần chạy có kiểm soát: 87 truy vấn, 2610 cặp đã chốt, 841 đoạn duy nhất; 65 truy vấn có bằng chứng trong tập, 22 truy vấn không có; 97 cặp Gold trong tập; không chạy truy hồi hoặc tiền xử lý; đầu vào chuẩn không đổi.

Mức suy giảm tuyệt đối từ Gold sang Extracted trên tập con có bằng chứng trong ứng viên:

| Phương pháp | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| Hard | 0.295512820513 | 0.396765734577 | 0.276923076923 | 0.307692307692 | 0.461538461538 |
| Soft | 0.034853479853 | 0.053058537402 | 0.030769230769 | 0.030769230769 | 0.058974358974 |

Phân tích lỗi:

- 341/841 đoạn duy nhất có khác biệt ngữ nghĩa Gold–Extracted.
- 322 khác biệt ở `evidence_periods`, 34 ở `statement_type`; 15 đoạn khác biệt cả hai trường.
- Hard Extracted loại 48/97 cặp Gold; 21 truy vấn mất toàn bộ Gold.
- Tập rà soát ưu tiên mất toàn bộ Gold gồm 22 đoạn duy nhất; đã rà soát 22/22 bằng bằng chứng Gold/nguồn hiện có và dấu vết mã hiện tại.
- Chưa xác lập đầy đủ nguyên nhân lịch sử tại thời điểm tạo dữ liệu.

Chính sách và kết quả kiểm định:

- Sử dụng tập con cố định 65 truy vấn có bằng chứng trong ứng viên.
- Hit@1/Hit@5: McNemar chính xác hai phía.
- RR, nDCG@5, Recall@5: hoán vị ghép cặp Monte Carlo hai phía, 20,000 lần lấy mẫu.
- Khoảng tin cậy bootstrap ghép cặp 95% chưa điều chỉnh: 20,000 lần lấy mẫu. Khóa JSON chuẩn: `unadjusted_paired_bootstrap_95_ci_mean_difference`.
- Các nhóm so sánh chính/phụ được xác định cho phân tích hậu nghiệm này. Điều chỉnh Holm riêng từng nhóm; kết luận có ý nghĩa thống kê dựa trên giá trị p đã điều chỉnh Holm.
- Nhóm chính Hard Gold so với Hard Extracted: cả năm chỉ số còn có ý nghĩa sau điều chỉnh Holm.
- Nhóm chính Soft Gold so với Soft Extracted: nDCG@5 còn có ý nghĩa; RR, Hit@1, Hit@5, Recall@5 không còn có ý nghĩa.
- Nhóm phụ Hard Extracted so với Soft Extracted: nDCG@5, Hit@5, Recall@5 còn có ý nghĩa; RR, Hit@1 không.
- Ý nghĩa thống kê không xác lập mức quan trọng thực tế, khả năng khái quát ra bên ngoài hoặc độ đầy đủ của bằng chứng.

Quy tắc báo cáo: phân biệt cơ chế lỗi quan sát được/tái hiện bằng triển khai hiện tại với nguyên nhân lịch sử tại thời điểm tạo dữ liệu. Bộ kết quả cuối dùng `mechanism_status`, `mechanism_items`, `observed_or_reproduced_mechanism_label_counts_overlapping`, `historical_generation_cause_confirmed=false`, `historical_generation_cause_fully_established=false`. Không khẳng định việc trích xuất ban đầu đã lỗi qua một nhánh mã lịch sử cụ thể khi không có dấu vết hoặc nhật ký đồng thời với lần tạo dữ liệu.

---

## 19. Trạng thái RQ2 hiện tại

Mục tiêu ổn định: đánh giá tập bằng chứng truy hồi có đủ hỗ trợ toàn bộ truy vấn hay không. Phân biệt cốt lõi: mức độ liên quan ≠ độ đầy đủ.

Biểu diễn yêu cầu đã chốt; hỗ trợ bằng chứng đang được gán nhãn, đánh giá phía sau chưa chốt:

```text
Truy vấn
→ các đơn vị bằng chứng bắt buộc
→ ánh xạ hỗ trợ từng đơn vị (đang gán nhãn, chưa chốt)
→ độ bao phủ bằng chứng Top-k (chưa triển khai/chưa chạy)
→ đầy đủ / chưa đầy đủ
```

Chỉ số dự kiến, chưa chốt quy tắc vận hành hoặc K:

```text
Sufficiency@k
Evidence-unit Coverage@k
```

Trạng thái:

- Mục tiêu tổng thể RQ2: ổn định.
- Cấu trúc/dữ liệu yêu cầu truy vấn: hoàn tất, chốt v1.
- Yêu cầu đủ điều kiện: 81 HUMAN_APPROVED, 155 đơn vị.
- Loại trừ ngữ nghĩa: 6 HUMAN_APPROVED_EXCLUSION.
- Tập truy vấn RQ1 chuẩn: 87, không đổi.
- Trường hợp chờ phân xử / yêu cầu chưa giải quyết / bản nháp trong dữ liệu chuẩn: 0 / 0 / 0.
- Ánh xạ hỗ trợ đơn vị: 4.650/4.650 cặp đã có nhãn, không còn `NEEDS_REVIEW`; 155/155 đơn vị đã nhập `human_support_sets`, chưa tạo Gold hỗ trợ cuối.
- Gán nhãn độ đầy đủ tổng thể: chưa hoàn tất do thiếu ánh xạ hỗ trợ.
- Quy tắc độ bao phủ/độ đầy đủ và K: chưa chốt.
- Bộ đánh giá ở cấp tập bằng chứng / thí nghiệm RQ2: chưa bắt đầu.
- Sẵn sàng đánh giá: false.

Tệp chuẩn: `data/gold/rq2/query_requirements.jsonl`, `data/gold/rq2/rq2_exclusions.jsonl`, `data/gold/rq2/manifest.json`. Loại Q031, Q050, Q051, Q058, Q062, Q085 chỉ trong RQ2. `required_evidence_units=null` biểu thị truy vấn bị loại vì yêu cầu mơ hồ, không phải truy vấn đủ điều kiện có không đơn vị.

Chưa có `unit_support.jsonl`. Yêu cầu và trích dẫn nguồn không phải nhãn ánh xạ ứng viên→đơn vị. Không sửa yêu cầu đã chốt dựa trên kết quả RQ2 tương lai; sửa lỗi thực tế phải có phiên bản mới được ghi nhận. D023 ghi quyết định chốt yêu cầu; D025 ghi quy trình gán nhãn đang dùng. Gold hỗ trợ chưa chốt; T003 còn tạm thời ở đặc tả độ bao phủ/mức đầy đủ và K.

Quy tắc đang dùng: `data/gold/rq2/rules/annotation_guideline.md` và `inference_rules.json`. Nội dung gán nhãn hiện hành nằm trong `data/gold/rq2/support_annotation/`, không còn dùng chỉ mục `audit_trail/` đã xóa. Mục 40–41 và D024 ghi bố trí lịch sử ngày 2026-10-11; mục 42 và D025 cập nhật bố trí hiện tại. Không tự coi vị trí bên dưới `data/gold/` là đã chốt Gold hỗ trợ.

---

## 20. P001 — Ba bản ghi nguồn gốc chuẩn mới — Đã giải quyết

Cả ba nhãn do người dùng rà soát đã được kiểm tra theo nội dung/cấu trúc bản ghi và ghép vào dữ liệu nguồn gốc chuẩn: `evidence_periods=[]`, `statement_type=NOTES`. Nguồn loại báo cáo là PARAGRAPH_TEXT cho p0019_text_003 và p0027_text_005; SECTION_TITLE cho p0030_text_001.

Truy vết sửa từng mã đầy đủ ở mục 8:

- `gold_provenance.evidence_periods`: null → []; diễn giải chính sách kế toán không gắn riêng với kỳ.
- `gold_provenance.statement_type`: null → NOTES; đoạn văn/tiêu đề thuyết minh hỗ trợ nhận diện mục nguồn.
- Các trường tương ứng trong `provenance_source`: null → PARAGRAPH_TEXT / SECTION_TITLE như trên.
- `annotation_status`: NEEDS_REVIEW trong tệp tạm (UNANNOTATED trong tệp chuẩn trước ghép) → ANNOTATED.
- `company/reporting_period/scope`: giữ từ thông tin mô tả tài liệu.
- Không cần PDF cho các đoạn được cung cấp; không khẳng định có lượt xác minh PDF mới.

Người dùng đã chấp nhận sửa đổi và việc sửa đã hoàn tất; giữ nguyên văn bản nguồn, `context` và `document_metadata`.

---

## 21. P002 — Rà soát 60 cặp liên quan — Đã giải quyết

Q070 30/30 và Q084 30/30 đều ANNOTATED trong dữ liệu liên quan chuẩn. Mỗi truy vấn có một cặp liên quan được xác nhận. Ghép 60 bản ghi theo `(query_id, chunk_id)` và kiểm tra với thành viên Top-30 mới. Không suy nhãn liên quan từ độ tương thích nguồn gốc.

---

## 22. P003 — Thông tin truy vấn nhúng — Đã sửa và làm rõ cơ chế

Các giá trị RANGE nhúng ban đầu trong v2 chưa được chứng minh là bản sao cũ: trích xuất mới bằng bộ xử lý thực tế từ nội dung Q070/Q084 mới cũng tạo các khoảng đó. Bộ phân tích đã nhầm quý dùng xác định báo cáo với kỳ bằng chứng.

Sửa được người dùng phê duyệt, không cần PDF vì dựa trên ngữ nghĩa rõ trong truy vấn:

```text
Q070 query_provenance.evidence_periods:
RANGE 2025-Q1 → []
Q084 query_provenance.evidence_periods:
RANGE 2026-Q2 -> []
```

Chỉ sửa các trường nhúng trên, sau đó ghim lại ba trường mã băm tập v2 trong tệp khóa. Không đổi mã ứng viên, thứ tự danh sách, thứ hạng, điểm hoặc thông tin máy trích xuất. Mã băm hiện tại ở mục 7.

Khi chạy, Hard/Soft đọc thông tin nguồn gốc chuẩn của truy vấn và `required_fields` từ `queries.jsonl`; bản ghi truy vấn trong tập v2 không có trường `required_fields`. Hai truy vấn chỉ yêu cầu company/reporting_period/scope/statement_type.

Bản thân bộ trích xuất truy vấn chưa được sửa và vẫn tạo RANGE cho các nội dung này. Không coi thông tin nhúng đã sửa là kết quả trích xuất gốc; không áp dụng sửa đổi này cho thông tin nguồn gốc trích xuất của ứng viên.

---

## 23. P004 — Xung đột trình kiểm tra — Đã giải quyết

Chạy chỉ đọc `src.rq1a.query_validation.validate_queries` trên truy vấn hiện tại trả FAIL ngày 2026-09-15:

- Q070: quy tắc Q025–Q089 buộc đủ năm trường bắt buộc theo thứ tự chuẩn.
- Q084: cùng lỗi.
- Không có lỗi phân tích cú pháp/cấu trúc/nguồn gốc trong kết quả đó.

Nguyên nhân trong mã trước đây: `_validate_required_fields` viết cố định quy tắc năm trường cho Q025–Q089. Luồng chạy đã chấp nhận yêu cầu bốn trường hợp lệ, không rỗng, khai báo rõ và không gọi toàn bộ trình kiểm tra độc lập trong `main.py`.

Đã sửa `src/rq1a/query_validation.py`: bỏ quy tắc cố định năm trường/thứ tự chuẩn và hằng số không còn dùng. Kiểm tra danh sách không rỗng, tên trường duy nhất thuộc tập cho phép, giá trị nguồn gốc tương ứng hợp lệ; nếu bắt buộc `evidence_periods` thì không được rỗng. Giữ các kiểm tra đầy đủ về cấu trúc nguồn gốc/ngày. Không thêm ngoại lệ theo mã truy vấn, tự chọn trường hoặc suy ngữ nghĩa. Ràng buộc thời gian có phù hợp hay không vẫn thuộc trách nhiệm gán nhãn theo D018, không do trình kiểm tra suy ra.

Kiểm tra chỉ đọc gần nhất, xác nhận 2026-09-17: 87 truy vấn PASS, 0 cảnh báo. Thử hồi quy chấp nhận tập con hợp lệ, từ chối danh sách rỗng, trùng lặp, tên lạ, kiểu bao/phần tử không hợp lệ, giá trị bắt buộc rỗng/null. Không sửa bản ghi đầu vào. Q070/Q084 giữ nguyên bốn trường bắt buộc.

Đây là sửa bất nhất trong kiểm tra độc lập, không sửa thuật toán xếp hạng. Không đổi tập đã chốt, truy vấn, nhãn, cấu hình, bộ so khớp, Hard/Soft hoặc kết quả đánh giá đã lưu. Không cần và không chạy lại thí nghiệm. PASS không đồng nghĩa đã xác nhận toàn bộ khả năng tái lập/nghiên cứu.

---

## 24. P005 — Gold Evidence v2 — Đã giải quyết

Tệp chuẩn: `data/gold/rq1/gold_evidence.jsonl`.

SHA256:

```text
15776e8fc4d771f2551b5ce215a39ae682c8619daef18bf0743f277d6af4b9bc
```

Có 87 bản ghi chỉ gồm `query_id` và `gold_evidence`; được tạo/kiểm tra từ nhãn liên quan v2 đã hoàn tất: 97 cặp liên quan, 65 truy vấn có Gold không rỗng, 22 rỗng.

Trong chuyển đổi, Q070/Q084 tạm thời không nằm trong Gold Evidence đang dùng để buộc bộ đánh giá từ chối khi nhãn liên quan còn chờ xử lý. Sau rà soát, khôi phục hai bản ghi bằng mã đoạn liên quan đã xác nhận, không sao chép chỗ giữ tạm rỗng. Giữ nguyên 85 bản ghi còn lại.

Mã băm trước v2: `02808313d3d34418c60d5fe486d0ced269f406e67103b2e3aa0d0946067fb90e`.

---

## 25. Hạn chế đã biết P006 — Gold Evidence ở cấp tập ứng viên

Phương pháp hiện tại tạo Gold Evidence từ các ứng viên liên quan trong Top-30 đã chốt.

Vì vậy, truy vấn không có bằng chứng trong tập ứng viên chỉ có nghĩa không có bằng chứng được gán nhãn liên quan trong Top-30 đã chốt. Không tự động diễn giải đây là lỗi độ thu hồi truy hồi ở cấp toàn kho ngữ liệu khi chưa có bộ Gold độc lập, toàn diện cho toàn kho.

---

## 26. P007 — Ghi nhận khả năng tái lập — Chưa đóng

Kết quả kiểm tra Git chỉ đọc tại thời điểm ghi nhận này:

```text
HEAD: 6ee91f41343c695b1941c77ca65b2b063895101c
worktree: DIRTY
```

Mã `ed09609815ba69c70b93eb424f55e27a2115baad` thuộc lần kiểm tra trước.

Ngày 2026-09-17, Git báo CURRENT_STATE, DECISION_LOG, cấu hình, Gold chuẩn, truy vấn, requirements.txt và src/rq1a/query_validation.py đã sửa; .gitattributes, .gitignore, tập/tệp khóa/kết quả v2, thư mục sao lưu chuyển đổi, đầu ra kiểm tra và plot_evaluation.py chưa được theo dõi. Tệp gán nhãn tạm và ba mã chuyển đổi dùng một lần đã xóa (mục 35). Lần cập nhật tài liệu được ghi nhận ở đây chỉ sửa CURRENT_STATE; thay đổi DECISION_LOG có trước. Chưa đưa thay đổi vào vùng chuẩn bị; trợ lý chưa tạo bản Git/đẩy lên kho từ xa cho trạng thái này. Chưa kiểm tra độ mới của kho từ xa/quyền đẩy.

Chưa tìm thấy bản kê đầy đủ liên kết mã/trạng thái thư mục làm việc, cấu hình, mã băm truy vấn/tập/nhãn và đầu ra cho thí nghiệm Gold v2 đã hoàn tất. Bản kê chuyển đổi không phải bản kê thí nghiệm. Thời gian sửa tệp không xác lập danh tính mã lịch sử.

Lần chạy tương lai cần ghi: bản Git/chênh lệch thư mục làm việc, mã băm truy vấn/tập/tệp khóa/Gold, cấu hình, TOP_N, lambda/trọng số, thời điểm, mã băm đầu ra. Mục 32 đã ghi mã băm đầu vào nhưng không được trình bày như bản kê tự động thu tại lúc chạy.

Tệp khóa v1 cha không có mã băm mã truy hồi. Chuyển đổi đã kiểm tra mã băm kho ngữ liệu, dấu vân tay truy hồi truy vấn, tham số BM25 và ghim triển khai hiện tại đã kiểm tra. Chưa chứng minh danh tính chính xác của triển khai lịch sử. Mã băm toàn tệp OLD_QUERIES khác mã băm toàn truy vấn trong khóa cũ, dù dấu vân tay mã/nội dung/thứ tự truy vấn khớp; bản kê đã ghi hạn chế này.

---

## 27. Hạng mục công việc hiện tại

Đã hoàn tất: chuyển đổi/đối chiếu thay đổi v2; rà soát 60 nhãn liên quan; ba nhãn nguồn gốc chuẩn mới; ghép dữ liệu chuẩn; sửa truy vấn nhúng/ghim lại; chọn cấu hình v2; Hard Gold, Soft Gold và đánh giá.

Cũng đã hoàn tất: kiểm tra chỉ đọc triển khai/đầu ra, chẩn đoán từng truy vấn, trực quan hóa đánh giá RQ1a/RQ1b, dọn dẹp đúng phạm vi, sửa trình kiểm tra độc lập, chuẩn hóa diễn đạt/cấu trúc RQ1b và bảo trì Git/thư viện. Công việc còn lại: giữ/rà soát trạng thái nhất quán, để người dùng commit/push thủ công, kiểm tra bản tải mới và viết Kết quả/Thảo luận. Không khởi động lại gán nhãn, BM25, Hard/Soft hoặc đánh giá chỉ vì tệp cũ vẫn ghi đang chờ.

Ngày 2026-10-11 đã hoàn tất phê duyệt cuối/ghép/chốt yêu cầu RQ2, di chuyển lịch sử và tổ chức đường dẫn Gold RQ1 (mục 40–41).

Đến 2026-10-25 đã hoàn tất RQ1c trên frozen benchmark: khảo sát nguồn, SG-STR, hai baseline, full inference, Gold/ranking evaluation, pair impact, ablation an toàn, hình minh họa và hợp nhất báo cáo/artifact (mục 43).

Tiếp theo: xây dựng/khóa tập kiểm thử độc lập cho SG-STR, đặc tả tối ưu trọng số trên development/validation; hoàn tất gán nhãn hỗ trợ RQ2 và kiểm tra đồng bộ (mục 42), chốt quy tắc bao phủ và K, sau đó triển khai đánh giá cấp tập trên xếp hạng đã chốt. Chưa khẳng định hoàn tất kiểm tra bản tải mới. Người dùng giữ quyền commit/push thủ công; trợ lý không thực hiện hai thao tác này.

---

## 28. Trạng thái kiểm tra và chấp nhận chốt dữ liệu

```text
Truy vấn / ứng viên mỗi truy vấn / cặp = 87 / 30 / 2610
Đoạn ứng viên duy nhất = 841
Nguồn gốc Gold đầy đủ = 841 ANNOTATED
Nhãn liên quan đầy đủ = 2610 ANNOTATED
Bản ghi Gold Evidence = 87
Mã/nội dung/thứ tự truy vấn so với tập v2 = khớp
Độ bao phủ ứng viên/nhãn = khớp
Cặp/mã đoạn trùng lặp = 0
evidence_periods nhúng của Q070/Q084 = []
required_fields của Q070/Q084 = 4
Mã băm ghim tập/tệp khóa = khớp
Kiểm tra so khớp/đánh giá khi chạy = PASS
Kiểm tra cùng thông tin = PASS
Trình kiểm tra truy vấn độc lập = PASS, 87 truy vấn / 0 cảnh báo (mục 23)
Bản kê thí nghiệm RQ1b = hoàn tất
Bản kê phân tích lỗi cuối = hoàn tất (rq1b_error_analysis_v2)
RQ1c full inference/evaluation/report = hoàn tất trên frozen benchmark hiện tại
RQ1c frozen pool/lock SHA-256 = khớp trước/sau
RQ1c holdout PDF độc lập = chưa có
Tái lập bản phát hành/bản tải mới = chưa kiểm tra
Yêu cầu đủ điều kiện/loại trừ RQ2 = đã chốt, 81 / 6
Đơn vị bằng chứng bắt buộc RQ2 = 155
Ánh xạ hỗ trợ/đánh giá RQ2 = đang gán nhãn, chưa chốt / chưa bắt đầu
```

Chỉ đồng bộ thủ công nguồn gốc truy vấn nhúng Q070/Q084; không khẳng định mọi thông tin truy vấn máy trích xuất nhúng đều bằng Gold. Giữ phân biệt Gold/Extracted ở cấp ứng viên. Kiểm tra cấu trúc/độ bao phủ không phải lượt kiểm tra PDF/ngữ nghĩa thời gian mới toàn diện cho cả 841 đoạn.

---

## 29. Việc còn phải làm

### Kiểm tra và khả năng tái lập

1. Đã giải quyết xung đột trình kiểm tra với D018. Cần đối chiếu OpenCV cục bộ với requirements trước khi khẳng định tái lập môi trường; không đổi dữ liệu/bộ so khớp hoặc chạy lại đánh giá v2 vì sửa trình kiểm tra.
2. Giữ trạng thái mã/thư mục làm việc/cấu hình/đầu vào/đầu ra với bản kê đầy đủ; người dùng tự kiểm tra và thực hiện commit/push, không giả định đã hoàn tất.
3. Đối chiếu có chủ đích thông tin phụ cũ: báo cáo thay đổi ban đầu, bản kê đồng bộ, cờ khóa v2 lúc tạo, tệp chuẩn bị ứng viên duy nhất. Không dùng chúng làm nguồn trạng thái gán nhãn hiện tại. Chỗ giữ Gold Evidence tạm đã xóa 2026-09-16, không nhập vào Gold chuẩn.
4. Hoàn tất/báo cáo kiểm tra thời gian toàn dữ liệu còn thiếu riêng; số lượng ANNOTATED không chứng nhận rà soát ngữ nghĩa toàn diện.

### RQ1a

5. Tổng hợp kiểm tra từng truy vấn/Hard/Soft v2 và hình vào khóa luận. Lần chạy Gold, hai góc đánh giá và chẩn đoán ban đầu đã hoàn tất (mục 33–34).
6. Lần chạy này chưa xác lập kiểm định ý nghĩa thống kê; không khẳng định có ý nghĩa thống kê từ riêng lần chạy đó.
7. Không chạy lại BM25: cơ sở là thứ hạng v2 đã chốt. Chạy lại main sẽ ghi đè xếp hạng/đánh giá v2; cần lưu trạng thái trước nếu thật sự cần chạy.

### RQ1b

8. Hard Extracted, Soft Extracted, đánh giá kết hợp, phân tích suy giảm và kiểm định ghép cặp đã hoàn tất; không chạy lại để sửa trình bày.
9. Chuẩn hóa diễn đạt/cấu trúc RQ1b đã hoàn tất: nhóm hậu nghiệm, thông tin khoảng tin cậy bootstrap ghép cặp chưa điều chỉnh và thuật ngữ cơ chế đã chốt trong `rq1b_error_analysis_v2`.
10. Đã kiểm tra số lượng khoa học, chỉ số, khoảng tin cậy, giá trị p, kết luận Holm không đổi; không chạy lại truy hồi, xếp hạng hoặc đánh giá kết hợp.
11. Người dùng tự ghi bản Git/đẩy trạng thái nhất quán; còn cần kiểm tra bản tải mới và viết Kết quả/Thảo luận.

### RQ1c

12. Giữ nguyên frozen benchmark và các artifact RQ1c đã khóa; không điều chỉnh phương pháp theo Gold hiện tại để tăng metric.
13. Xây dựng tập PDF độc lập theo tài liệu/doanh nghiệp/kỳ/layout mới, gồm cả bảng xác định được và nguồn thật sự mơ hồ; không chia ngẫu nhiên theo chunk.
14. Chốt protocol development/validation/test. Chỉ tối ưu trọng số định vị, Soft lambda/trọng số trường và decision thresholds trên development/validation; khóa code/config/hash trước test độc lập.
15. Nếu đánh giá correctness cấp giá trị, bổ sung Gold `value_index → source bbox → column → header path → period`; hiện nhãn này chưa có.

### RQ2

16. Yêu cầu/loại trừ đã hoàn tất và chốt. Bộ quy tắc gán nhãn đang dùng ở `data/gold/rq2/rules/`; còn cần chốt quy tắc độ bao phủ/độ đầy đủ cấp tập và K chính/phụ. Không gán nhãn lại yêu cầu đã duyệt theo kết quả.
17. Hoàn tất nhãn hỗ trợ còn thiếu, rà soát nhóm hỗ trợ và đồng bộ các tệp làm việc theo mục 42, sau đó mới chốt `unit_support.jsonl` theo yêu cầu riêng. Không coi nhãn liên quan RQ1 hoặc việc đã điền trường là xác nhận hỗ trợ đúng ngữ nghĩa.
18. Chỉ khi Gold hỗ trợ và đặc tả đánh giá sẵn sàng mới triển khai bộ đánh giá cấp tập và chạy RQ2 phía sau xếp hạng đã chốt; không hàm ý truy hồi/xếp hạng lại.

---

## 30. Thay đổi trong các phiên trước

### Từ 2026-09-14 đến 2026-09-15

- Làm rõ thiết kế RQ1 có kiểm soát cuối cùng.
- Xác nhận BM25 Top-30 là tập ứng viên hiện tại.
- Xác nhận nguồn gốc ứng viên là nội tại, mức độ liên quan thuộc từng cặp.
- Xác nhận RQ1b dùng cùng tập, chỉ đổi nguồn gốc ứng viên Gold → Extracted.
- Xác nhận không sửa nguồn gốc Extracted bằng Gold.
- Xác nhận Soft hiện tại không dùng độ tin cậy nguồn gốc.
- Sửa ngữ nghĩa thời gian Q070 và Q084.
- Bỏ diễn đạt về thời gian áp dụng khỏi Q070/Q084.
- Đặt `evidence_periods=[]` và bốn trường nguồn gốc bắt buộc cho Q070/Q084.
- Tạo/kiểm tra tập ứng viên v2: 87 truy vấn, 2610 cặp, 841 đoạn duy nhất; tái sử dụng an toàn 838 nhãn nguồn gốc, cần ba nhãn mới; tái sử dụng an toàn 2550 nhãn liên quan, cần rà soát 60 cặp theo phiên bản truy vấn.
- Rà soát Top-30 Q070, xác định `p0020_text_001` là ứng viên trả lời trực tiếp.
- Rà soát Top-30 Q084, xác định `p0028_text_003` là ứng viên trả lời trực tiếp.
- Ban đầu mô tả thông tin nguồn gốc truy vấn nhúng Q070/Q084 là cũ; kiểm tra nguồn sau đó xác lập đây là kết quả phân tích mới nhưng sai ngữ nghĩa thời gian (mục 22).
- Xác nhận thông tin mô tả cũ tự nó không yêu cầu truy hồi lại.
- Làm rõ đóng góp RQ2 là đánh giá độ đầy đủ ở cấp tập bằng chứng.
- Giữ đặc tả chính xác đơn vị bằng chứng ở trạng thái tạm thời tại thời điểm đó.
- Điều chỉnh cách trình bày đóng góp, không khẳng định tính mới dựa trên độ tin cậy.

---

### Hoàn tất thêm — 2026-09-15

- Tạo ba tệp tạm đúng phạm vi: 60 cặp liên quan, 36 bản ghi nguồn gốc duy nhất, hai chỗ giữ Gold Evidence còn chờ.
- Chấp nhận ba nhãn nguồn gốc mới của người dùng; toàn bộ 36 bản ghi nguồn gốc tạm thành ANNOTATED.
- Nhập 60 nhãn liên quan do người dùng hoàn tất (2 liên quan/58 không liên quan); tái sử dụng 2550 bản ghi.
- Nguồn gốc chuẩn: 841/841 ANNOTATED; liên quan chuẩn: 2610/2610 ANNOTATED.
- Tạo lại Gold Evidence chuẩn cho 87 truy vấn: 97 cặp liên quan, 65 có bằng chứng/22 không có trong tập.
- Giữ Gold trước ghép tại `data/migrations/finalize_gold_q070_q084/`; bản v1 cũ còn tại `data/migrations/sync_gold_to_pool_v2/`.
- Người dùng chỉ sửa rõ `evidence_periods` nhúng Q070/Q084 thành []; cập nhật mã băm khóa v2, giữ xếp hạng và nguồn gốc máy.
- Chuyển cấu hình tập/tệp khóa/mã băm ghim/đầu ra sang v2. Hoàn tất lần chạy Gold trên tập đã chốt: Hard giữ 413, Soft xếp hạng 2610; kiểm tra cùng thông tin PASS.
- Kiểm tra mã băm đầu vào được bảo vệ và đầu ra lịch sử không đổi sau chạy. Không chạy BM25/chia đoạn hoặc thí nghiệm chế độ trích xuất.
- Kiểm tra lại trình kiểm tra độc lập: còn hai lỗi trường bắt buộc. Ghi HEAD/thư mục làm việc/mã băm chính xác; lúc đó vẫn thiếu bản kê đầy đủ lần chạy.

---

### Bảo trì gần nhất — Xác minh 2026-09-17

- Sửa kiểm tra `required_fields` độc lập theo D018 hiện có: 87 truy vấn PASS, 0 cảnh báo.
- Thêm .gitattributes, .gitignore và khai báo matplotlib>=3.10,<4 trong requirements.txt.
- Kiểm tra lại 52 tệp Python đang dùng, phép ghép/thứ hạng/mã băm dữ liệu, tính nhất quán xếp hạng/đánh giá đã lưu. Không chạy main.py, truy hồi, ghi đè Gold hoặc viết lại đánh giá.
- Phát hiện OpenCV cục bộ không khớp yêu cầu; môi trường không đổi. Việc ghi bản Git/đẩy và bản kê đầy đủ còn chờ tại thời điểm đó. Phạm vi/hạn chế ở mục 36.

---

## 31. Danh sách kiểm tra cập nhật

```text
[x] Ghép ba nhãn nguồn gốc mới vào tệp chuẩn (không khẳng định đã ghi bản Git)
[x] Ghép nhãn liên quan Q070 30/30
[x] Ghép nhãn liên quan Q084 30/30
[x] Sửa query_provenance nhúng và ghim lại khóa v2
[x] Sửa trình kiểm tra độc lập, tập truy vấn hiện tại đạt
[x] Tạo lại Gold Evidence v2 từ nhãn liên quan hoàn tất
[x] Đạt kiểm tra khi chạy/độ bao phủ/bộ đánh giá
[x] Đạt kiểm tra nhất quán truy vấn/luồng chạy/bộ đánh giá
[ ] Hoàn tất chấp nhận toàn bộ môi trường/khả năng tái lập
[x] Ghi mã băm hiện tại của tập, khóa, nhãn
[x] Tạo bản kê đầy đủ thí nghiệm RQ1b
[x] Hoàn tất chạy/đánh giá Gold RQ1a v2
[x] Hoàn tất kiểm tra chỉ đọc nhất quán triển khai/đầu ra
[x] Tạo mã vẽ đánh giá và 10 cặp hình PNG/PDF
[x] Dọn tệp tạm/mã dùng một lần đúng phạm vi
[ ] Nghiệm thu cuối khả năng tái lập/nghiên cứu
[x] Hoàn tất chạy RQ1b
[x] Chốt diễn đạt/cấu trúc phân tích lỗi RQ1b (rq1b_error_analysis_v2)
[x] Hoàn tất kiểm định thống kê ghép cặp RQ1b
[x] Tạo và kiểm tra trực quan sáu cặp hình phân tích lỗi RQ1b PNG/PDF
[ ] Viết Kết quả/Thảo luận RQ1b
[x] Chốt yêu cầu truy vấn/loại trừ RQ2
[ ] Chốt Gold hỗ trợ, quy tắc chỉ số, K của RQ2
```

Không suy hoàn tất từ công việc dự kiến; không nhầm cập nhật tệp nhãn với ghi bản Git.

---

## 32. Tệp, cấu trúc dữ liệu và nguồn thẩm quyền hiện tại

### Đường dẫn đang dùng và luồng chạy

- Truy vấn / nguồn gốc chuẩn truy vấn / `required_fields`: `data/queries/queries.jsonl`.
- Tập đã chốt và bản thông tin máy của ứng viên: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`.
- Tệp khóa đã chốt: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`.
- Nguồn gốc chuẩn ứng viên: `data/gold/rq1/candidate_provenance.jsonl`.
- Nhãn liên quan theo truy vấn: `data/gold/rq1/candidate_annotations.jsonl`.
- Gold cho bộ đánh giá RQ1: `data/gold/rq1/gold_evidence.jsonl`, không phải chỗ giữ trong tệp truy vấn.
- Yêu cầu/loại trừ RQ2 có thẩm quyền: `data/gold/rq2/query_requirements.jsonl`, `data/gold/rq2/rq2_exclusions.jsonl`; thông tin bản phát hành: `data/gold/rq2/manifest.json`.
- Quy tắc RQ2: `data/gold/rq2/rules/`; tệp đang gán nhãn: `data/gold/rq2/support_annotation/`. `audit_trail/` đã dọn; `data/output/rq2/metrics_foundation/` là nền tảng chỉ số chưa chạy official evaluation. Không đọc đệ quy các bản làm việc làm Gold.
- Kết quả/đánh giá Gold và Extracted: `data/output/rq1/` (mục 16, 18).
- Phân tích lỗi/thống kê RQ1b: `data/output/rq1/rq1b/v2/error_analysis/`.

Cấu hình hiện tại: TOP_N=30; frozen-only=True; REBUILD_CHUNKS=False; CANDIDATE_POOL_BUILD_ONCE=True; FINAL_QUERY_SET_PENDING=False; PREPARE_CANDIDATE_PROVENANCE=False; PREPARE_CANDIDATE_PROVENANCE_BATCHES=False; BUILD_GOLD_EVIDENCE=False; RUN_HARD_FILTERING=True; RUN_SOFT_RERANKING=True; RUN_EVALUATION=True; RERANK_PROVENANCE_MODES=("gold",). RQ1b chạy bằng ghi đè chế độ Extracted trong bộ nhớ và có ghi nhận; `config.py` vẫn là Gold. Do đó chạy lại `python -B main.py` sẽ chạy/ghi đầu ra Gold v2, không tái hiện RQ1b nếu không chủ động đổi chế độ hoặc theo quy trình bản kê.

Đánh giá cơ sở BM25 dùng candidate.rank; Hard/Soft dùng final_rank. Chi tiết triển khai: tiêu chí phụ phá hòa của Soft dùng `base_score` đã chuẩn hóa/làm tròn được lưu, không phải điểm BM25 thô lưu riêng. Cách viết tắt “raw BM25” trong MASTER_CONTEXT không nên hiểu theo nghĩa đen.

### Cấu trúc tệp chuẩn thực tế

- Nhãn ứng viên: query_id, chunk_id, relevance, negative_type, annotation_status, annotation_note, annotator.
- Nguồn gốc ứng viên: chunk_id, document_id, source_file, source_location, chunk_type, text, context, document_metadata, appears_in_queries, gold_provenance, provenance_source, annotation_status, annotation_note, annotator.
- gold_provenance/provenance_source: company, reporting_period, evidence_periods, scope, statement_type.
- Gold Evidence chỉ có query_id, gold_evidence; không có thứ hạng/trạng thái trong bản ghi chuẩn.
- Kỳ: kỳ báo cáo là đối tượng; kỳ bằng chứng là danh sách POINT_IN_TIME hoặc RANGE. Trường chưa biết là null khi chờ xử lý; đoạn chính sách đã xác minh dùng [].

Cấu trúc tạm lịch sử: `gold_evidence_q070_q084_temp.jsonl` có thêm annotation_status/annotation_note và hai chỗ giữ rỗng NEEDS_REVIEW, không phải cấu trúc chuẩn mới. Nguồn gốc tạm có 36 ANNOTATED, liên quan tạm có 60 ANNOTATED. Cả ba tệp tạm đã xóa 2026-09-16 sau kiểm tra dữ liệu chuẩn; trạng thái chỗ giữ không biểu thị công việc gán nhãn còn lại hiện nay.

### Tệp phụ và lịch sử

- `audit_pool_delta.py`: đã xóa 2026-09-16; trước đây là mã hỗ trợ so sánh, cần bản nhãn v1 tương ứng.
- `migrate_candidate_pool_v2.py`: đã xóa 2026-09-16; trước đây chuyển đổi một lần. Thông tin truy vấn trích xuất ban đầu khác sửa nhúng được duyệt sau đó.
- `sync_gold_to_pool_v2.py`: đã xóa 2026-09-16; trước đây chuẩn bị một lần, không phải mã chốt cuối. Không hướng dẫn phiên sau chạy các mã không còn tồn tại.
- `data/output/rq1/shared/audit/pool_delta_report.*`: thay đổi lịch sử trước gán nhãn; mã băm/trạng thái không phải trạng thái hoàn tất mới nhất.
- `data/migrations/sync_gold_to_pool_v2/manifest.json`: bản chờ xử lý/trước chốt, giữ mã băm tập cũ; không coi là bản kê lần chạy hiện tại.
- `data/output/rq1/shared/unique_candidates_for_provenance.jsonl`: không được cập nhật trong đồng bộ chuẩn v2; không dùng xác định thành viên đang dùng. Cờ PREPARE đang tắt.
- `candidate_provenance.before_statement_taxonomy_migration.jsonl`: bản sao lịch sử, không phải nguồn gốc đang dùng.

### Mã băm đầu vào lịch sử — Bản kiểm tra, không phải bản kê lần chạy được tạo hồi tố

| Tệp | SHA256 |
|---|---|
| queries.jsonl | 970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc |
| chunks.jsonl | 9790df4a6d13c5737c37d635cc90dd882c3c7fd6ee4e064719225051e2594e26 |
| query_candidates_v2.jsonl | 52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f |
| query_candidates_v2.lock.json | 3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be |
| candidate_provenance.jsonl | 772a8449450307dfb64cafeb75f1638688a52ce889aeb34d2b8ddb7ef6156085 |
| candidate_annotations.jsonl | d28e61c623a8920ca6d9c9e742f148d8afa436c5e2c6b0133ac7704a615cf05c |
| gold_evidence.jsonl | 15776e8fc4d771f2551b5ce215a39ae682c8619daef18bf0743f277d6af4b9bc |
| config.py | 31604bbd859a79e7103bc50c42c407d6ed6500d263841666b02dace35305db10 |

Mã băm cấu hình trong bảng lịch sử không phải mã băm hiện tại. Ngày 2026-10-11, SHA-256 của `config.py` là `768b058c61cc82b12e3a36293102abaa2b3a9145ad8e41805080e593e175d495` sau sửa riêng đường dẫn Gold. Mã băm dữ liệu/tập/tệp khóa RQ1 ở trên không đổi. Tra đường dẫn Gold đã chuyển qua `data/output/gold_relocation_manifest_20261011.json`; không viết lại mã băm lần chạy gốc.

Kho ngữ liệu vẫn có 2383 đoạn; việc chốt/chuyển đổi cấp tài liệu không đổi trong phiên được ghi nhận. Không thông qua câu hỏi nghiên cứu, công thức điểm, cấu trúc chuẩn hoặc phương pháp dựa trên độ tin cậy mới. MASTER_CONTEXT giữ phiên bản 1.1/nội dung không đổi; D022 ghi quyết định chọn phiên bản bộ đánh giá đang dùng.

---

## 33. Kiểm tra đánh giá chỉ đọc và phát hiện chẩn đoán — 2026-09-16

Phiên kiểm tra đọc triển khai/vị trí gọi trong main.py, config.py, provenance_matching.py, hard_filter.py, soft_reranker.py, ranking_metrics.py cùng đầu vào/đầu ra v2. Không chạy truy hồi, sửa nhãn hoặc ghi đè đầu ra thí nghiệm.

Đã kiểm tra:

- Nạp/kiểm tra cấu trúc BM25, Gold Evidence và đầu ra phương pháp đều đạt.
- Đánh giá trong bộ nhớ tái hiện chỉ số tổng hợp đã lưu và toàn bộ 261 bản ghi từng truy vấn; chẩn đoán Hard/Soft cũng khớp.
- Gọi Hard/Soft trong bộ nhớ, không có đường dẫn đầu ra, tái hiện xếp hạng đã lưu với đầu vào/cấu hình hiện tại. Điều này xác lập tái lập hiện tại, không chứng minh phiên bản mã lịch sử dùng ngày 15 tháng 9.
- Hai phương pháp có cùng required_fields và field_matches cho cả 2610 cặp.
- Thành viên nhãn liên quan chuẩn khớp cặp v2; thành viên relevance=1 khớp tệp Gold Evidence riêng.
- Mã băm ghim tập/tệp khóa khớp; kiểm tra lại mã băm đầu vào ở mục 32 không đổi ngày 16 tháng 9.

### Chẩn đoán từ tệp v2 hiện tại

Hard loại 2197/2610 cặp, giữ 413. Cả 97/97 cặp liên quan đều còn; filtered_gold_audit rỗng. Số thất bại theo trường có chồng lấn: company=1221, reporting_period=1459, evidence_periods=1884, scope=857, statement_type=997; không cộng thành số ứng viên bị loại riêng biệt.

Soft nâng 60 cặp liên quan, giữ nguyên 37, hạ 0. Thay đổi thứ hạng = thứ hạng BM25 trừ thứ hạng cuối Soft; trung bình=4.79381443299, trung vị=2. Điểm nguồn gốc cặp liên quan có trung bình/trung vị=1.0/1.0. Với 2513 cặp không liên quan, trung bình=0.488818145643, trung vị=0.4; vẫn có 316 cặp không liên quan đạt 1.0. Tương thích nguồn gốc không đồng nghĩa liên quan nội dung. Không hạ cặp nào trong lần chạy Gold này không chứng minh khả năng chống chịu lỗi chế độ trích xuất.

Số truy vấn đạt Hit@5 trên tập con có bằng chứng: BM25=46/65, Hard=64/65, Soft=62/65. Tập con cố định theo tập ứng viên đã chốt + Gold Evidence, không chọn riêng cho từng phương pháp. Có 29 truy vấn nhiều mã Gold và 31 truy vấn có Gold tốt nhất ở hạng BM25 1.

| Truy vấn | Hạng Gold tốt nhất BM25 | Hạng Gold tốt nhất Hard | Hạng Gold tốt nhất Soft | Quan sát |
|---|---:|---:|---:|---|
| Q069 | 5 | 1 | 3 | Trường hợp Hard mất Gold trước đây không còn áp dụng cho v2 |
| Q070 | 3 | 1 | 1 | Truy vấn chính sách đã sửa có bốn trường bắt buộc |
| Q080 | 10 | 1 | 2 | Hard hiện tại giữ bằng chứng Gold |
| Q084 | 22 | 5 | 7 | Soft nâng 15 vị trí nhưng vẫn không đạt Top-5 |
| Q017 | 26 | 2 | 11 | Hard đạt Top-5; Soft không đạt |
| Q032 | 13 | 8 | 10 | Cả hai không đạt Top-5 dù giữ Gold |
| Q044 | 30 | 1 | 5 | Mức nâng lớn nhất từng cặp của Soft: 25 vị trí |

Trong truy vấn có bằng chứng, Soft không đạt Top-5 ở Q017/Q032/Q084; Hard chỉ ở Q032. Không trộn nhận định lịch sử v1 về bốn lần mất Gold tại Q069/Q070/Q080 với kết quả này. Thay đổi giữa các phiên bản bộ đánh giá không phải thí nghiệm loại bỏ thành phần có kiểm soát của bộ so khớp.

### Phát hiện triển khai/kiểm tra chưa giải quyết

- Xung đột trình kiểm tra truy vấn độc lập lịch sử đã giải quyết sau đó (mục 23); các vấn đề dưới vẫn mở.
- Thử kiểm tra phát hiện thiếu xác minh số hữu hạn cho điểm/trọng số và chưa đầy đủ kiểm tra khoảng thời gian, kể cả start > end. Đây là khoảng trống kiểm tra, không xác lập dữ liệu hiện tại bị hỏng; chưa sửa.
- Riêng bộ đánh giá không phải cổng kiểm tra đồng bộ nhãn/mã băm. Phiên này đã kiểm tra rõ đồng bộ/mã ghim; không giả định mọi lần gọi bộ đánh giá tương lai tự làm vậy.
- main.py có thể ghi đè xếp hạng/đánh giá v2. Nhánh thất bại/bỏ qua có thể để lại tệp cũ; chỉ thấy tệp tồn tại không chứng minh một lần chạy mới thành công.
- Không tìm thấy bản kê đầy đủ thí nghiệm lịch sử. Danh tính mã lịch sử chưa được chứng minh dù đầu ra hiện tại trong bộ nhớ khớp.
- Kiểm tra chỉ RQ1a ban đầu không có ý nghĩa thống kê hoặc kết quả Gold→Extracted. Các kết quả RQ1b đó hiện ở mục 18, 37. Chỉ số xếp hạng vẫn chưa đo độ đầy đủ RQ2.

Kết luận: kết quả mô tả Gold v2 hiện tại nhất quán nội bộ, còn vấn đề kiểm tra/tái lập. Không quan sát sai lệch nghiêm trọng trong tính chỉ số qua kiểm tra đã làm. Đây không phải lượt kiểm tra mới toàn diện PDF/nhãn thời gian.

---

## 34. Trực quan hóa đánh giá và chuẩn bị trình bày

Đã triển khai `plot_evaluation.py` tại thư mục gốc, hỗ trợ hai chế độ chỉ đọc độc lập:

- `--evaluation-dir`: đọc ranking_metrics.json, per_query_metrics.jsonl, hard_diagnostics.json, soft_diagnostics.json; kiểm tra nhất quán, in tóm tắt/truy vấn đại diện trước khi vẽ.
- `--error-analysis-dir`: đọc bảy tệp phân tích lỗi RQ1b đã chốt; kiểm tra số lượng/phép ghép/trường thống kê/mã băm đầu ra trong bản kê rồi vẽ thống kê lỗi.

Mã vẽ không tạo nhãn Gold, kết quả xếp hạng hoặc chỉ số thí nghiệm.

```powershell
py plot_evaluation.py --evaluation-dir data/output/rq1/rq1a/v2/evaluation
python plot_evaluation.py --error-analysis-dir data/output/rq1/rq1b/v2/error_analysis
```

Cần ít nhất một trong `--evaluation-dir`, `--error-analysis-dir`. Tùy chọn `--output-dir` đổi nơi lưu hình khi vẽ một thư mục đầu vào. Mặc định lưu tại `figures/` của thư mục đầu vào tương ứng. Chạy lại chỉ thay tệp hình, không chạy main.py. PNG 300 dpi, PDF dạng véc-tơ, mặc định không mở plt.show() tương tác.

Đã kiểm tra 10 hình / 20 tệp; mỗi tên dưới có .png và .pdf:

1. `01_rq1a_candidate_conditional`: so sánh xếp hạng chính trên tập con cố định 65 truy vấn.
2. `02_improvement_over_bm25`: tăng chỉ số tuyệt đối, không phải phần trăm.
3. `03_candidate_pool_coverage`: 65 có bằng chứng / 22 không có trong tập, không phải độ thu hồi toàn kho.
4. `04_hard_gold_filtering`: lọc ứng viên và khả năng giữ Gold.
5. `04b_hard_field_failures`: số khác biệt chồng lấn, không phải nhóm loại trừ nhau xếp chồng.
6. `05_soft_gold_rank_movement`: cặp liên quan được nâng/giữ/hạ.
7. `06_provenance_vs_relevance`: trung bình/trung vị điểm và số cặp không liên quan có điểm=1; không tạo phân bố thô giả định.
8. `07_soft_rank_change_distribution`: thay đổi thứ hạng thực tế từng cặp Gold.
9. `08_q084_case_study`: thứ hạng đọc từ đầu ra từng truy vấn; không tự tạo nội dung truy vấn từ tệp đó.
10. `09_all_vs_candidate_conditional`: hai góc nhìn cùng bộ đánh giá, không phải hai dữ liệu độc lập.

Kiểm tra vẽ đạt; đã xem trực quan hình đại diện. Thử đầu vào sai trong bộ nhớ bao gồm bản ghi truy vấn trùng, tổng hợp bất nhất, dấu thay đổi hạng bất nhất. Không tạo mã kiểm thử riêng. Bốn tệp đánh giá nguồn không đổi.

Hình đề xuất cho trang trình bày chính: 01, 04, 06 và tùy chọn 08; còn lại hỗ trợ báo cáo/phụ lục. Đây là gợi ý trình bày, không phải quyết định nghiên cứu mới. Đã cung cấp nội dung biểu diễn/so khớp nguồn gốc cho trình bày trong hội thoại; không tạo tệp trình chiếu thực tế.

Giới hạn diễn giải hình RQ1a: chỉ trực quan hóa kết quả Gold; `metric_degradation={}` lịch sử nghĩa là không có kết quả suy giảm trong tệp RQ1a, không phải suy giảm bằng không. Suy giảm/kiểm định RQ1b nằm riêng ở mục 18, 37. Cả hai thí nghiệm không đo tỷ lệ không tìm thấy ở toàn kho hoặc độ đầy đủ RQ2.

Kiểm tra trực quan hóa phân tích lỗi RQ1b đạt; mã băm nguồn không đổi. Sáu tên bổ sung (12 tệp PNG/PDF) tại `data/output/rq1/rq1b/v2/error_analysis/figures/`:

1. `10_rq1b_provenance_mismatch_overview`: 500 đoạn không khác biệt so với 341 có khác biệt; số theo trường chồng lấn.
2. `11_rq1b_failure_mechanisms`: nhãn cơ chế quan sát/tái hiện bằng triển khai hiện tại có chồng lấn, không phải nguyên nhân lịch sử đã chứng minh.
3. `12_rq1b_hard_extracted_impact`: giữ 49/97 cặp Gold, loại 48/97; 21/65 truy vấn có bằng chứng mất toàn bộ Gold.
4. `13_rq1b_gold_to_extracted_degradation`: suy giảm trung bình ghép cặp, khoảng tin cậy bootstrap 95% chưa điều chỉnh và dấu ý nghĩa dựa trên Holm.
5. `14_rq1b_filtered_gold_failed_fields`: cả 48 cặp Gold bị loại đều không khớp evidence_periods; 9 còn không khớp statement_type; số đếm chồng lấn.
6. `15_rq1b_priority_mechanisms`: cơ cấu cơ chế của 22 đoạn ưu tiên duy nhất, không phải ước lượng tỷ lệ phổ biến toàn kho.

Hình và bộ JSON/JSONL cuối dùng chú thích/thông tin mô tả nhất quán để phân biệt cơ chế hiện tại với lịch sử, khoảng tin cậy chưa điều chỉnh với ý nghĩa theo Holm. Hình 15 nói rõ các nhãn không phải nguyên nhân lịch sử tại thời điểm tạo dữ liệu đã xác lập.

---

## 35. Dọn dẹp và thay đổi phiên gần nhất — 2026-09-16

Đã xóa khỏi data/gold sau đối chiếu tệp chuẩn:

- `candidate_annotations_q070_q084_temp.jsonl`: 60 cặp đã rà soát và nhập.
- `candidate_provenance_q070_q084_temp.jsonl`: 36 bản ghi đã rà soát và nhập; appears_in_queries tạm chỉ giới hạn hai truy vấn.
- `gold_evidence_q070_q084_temp.jsonl`: hai chỗ giữ rỗng NEEDS_REVIEW đã lỗi thời, không phải Gold có thẩm quyền.

Đã xóa mã dùng một lần tại thư mục gốc sau kiểm tra tham chiếu luồng chạy:

- `audit_pool_delta.py`.
- `migrate_candidate_pool_v2.py`.
- `sync_gold_to_pool_v2.py`.

Các mã này không thuộc đường thực thi main/src hiện tại. Chúng chưa được Git theo dõi khi xóa; không khẳng định Git khôi phục được mã chính xác. Chưa xác minh có bản mã nguồn phục hồi được. Dữ liệu/bản kê/bản sao chuyển đổi còn, nhưng không thay thế triển khai đã xóa khi tái lập chính việc chuyển đổi.

Đã giữ: main.py, config.py, plot_evaluation.py, mọi mô-đun src, bản cấu hình lịch sử kể cả config.before_hard_soft_run_20260911.py, hai tập/tệp khóa đã chốt, Gold chuẩn, lưu trữ chuyển đổi, đầu ra thí nghiệm/hình. So sánh mã băm chỉ thấy các xóa có chủ đích; không sửa dữ liệu/cấu hình/tệp thí nghiệm đang dùng. Kiểm tra cú pháp 52 tệp Python đang dùng và nhập main/plot_evaluation không chạy đạt. Dọn dẹp không kích hoạt truy hồi, chia đoạn hoặc thí nghiệm.

Công việc gán nhãn hiện còn không được biểu thị bởi các chỗ giữ đã xóa. Xung đột quy tắc kiểm tra được giải quyết sau đó (mục 23). RQ1b và phân tích lỗi ưu tiên đúng phạm vi hiện hoàn tất (mục 18, 37). Còn: nhất quán môi trường, theo dõi Git/bản phát hành, Kết quả/Thảo luận và thiết kế RQ2 chính xác. Không suy ra kiểm tra nội dung thời gian toàn diện từ số ANNOTATED.

Lần cập nhật ngữ cảnh v1.3 trước đó giữ MASTER_CONTEXT v1.1, DECISION_LOG v1.2 nguyên từng byte; bản trạng thái được ghi nhận tại phiên này nâng CURRENT_STATE lên v1.4. Không thông qua/hủy quyết định mới. Trình tự nghiên cứu trong MASTER_CONTEXT là lộ trình thiết kế, không khẳng định các bước gán nhãn/RQ1a đã làm vẫn chờ; trạng thái thực hiện bên trên được ưu tiên.

---

## 36. Bảo trì và kiểm tra trước khi đẩy kho — Trạng thái 2026-09-17

### Thay đổi đã hoàn tất ngoài logic thí nghiệm

- `src/rq1a/query_validation.py`: kiểm tra tập con trường bắt buộc được gán nhãn rõ; không gắn quy tắc năm trường theo mã truy vấn. Đây là triển khai D018 hiện có, không phải thiết kế mới.
- `.gitattributes`: `*.json -text`, `*.jsonl -text` tắt chuyển đổi văn bản/xuống dòng Git cho tệp nhạy mã băm. Python/Markdown/văn bản dùng xuống dòng LF khi lấy từ Git. Kiểm tra thuộc tính Git xác nhận tắt chuyển đổi ở truy vấn/kho/tập/tệp khóa đang dùng. Không chuẩn hóa lại dữ liệu, ghim lại khóa hoặc viết lại chỉ mục Git. Chưa thử vòng tải bản mới.
- `.gitignore`: bỏ qua bộ nhớ đệm Python/môi trường cục bộ và tệp thông tin bí mật .env, giữ dữ liệu đánh giá/đầu ra thí nghiệm. Kiểm tra bỏ qua đạt; không xóa bí mật đã được theo dõi hoặc chứng minh không còn bí mật.
- `requirements.txt`: thêm `matplotlib>=3.10,<4`; bản cài là 3.10.9. Không cài/gỡ thư viện trong đợt bảo trì.

### Bằng chứng kiểm tra

- 52 tệp Python đang dùng đạt cú pháp; nhập main/plot_evaluation thành công mà không chạy điểm vào.
- Trình kiểm tra truy vấn: 87/87 PASS, không cảnh báo; thử đầu vào sai vẫn từ chối required_fields sai dạng.
- Tập: 87 truy vấn, mỗi truy vấn 30 ứng viên, 2610 cặp riêng biệt; mã ứng viên tham chiếu kho 2383 đoạn.
- Nguồn gốc chuẩn: 841 bản ghi ANNOTATED duy nhất khớp chính xác thành viên đoạn trong tập. Liên quan: 2610 ANNOTATED; Gold Evidence khớp 97 cặp liên quan.
- Mã/nội dung/thứ tự truy vấn hiện tại khớp tập; thứ hạng liên tục; kiểm tra SHA256 truy vấn/kho/tập/tệp khóa đạt.
- Kiểm tra đánh giá 261 bản ghi từng truy vấn đạt. Hạng cuối Hard/Soft, kích thước xếp hạng, hạng liên quan đã lưu khớp chỉ số từng truy vấn. Vẫn có 65 truy vấn có bằng chứng / 22 không có trong tập; Hard giữ 97/97 Gold; Soft nâng 60, giữ 37, hạ 0.
- So sánh mã băm toàn thư mục làm việc xác nhận bảo trì chỉ sửa trình kiểm tra, requirements và hai tệp cấu hình Git mới. Kiểm tra tiếp theo chỉ đọc. Cập nhật tài liệu này là riêng, không đổi tệp thí nghiệm.
- Quét mẫu bí mật không thấy dạng khóa/mã truy cập được thử; không phải kiểm tra bảo mật toàn diện. Không có tệp Git nhìn thấy lớn hơn 50 MiB; lớn nhất khoảng 10.17 MiB.

### Hạn chế còn lại và khả năng phát hành

- Trình Python cục bộ có `opencv-python 5.0.0.93`, chưa cài `opencv-python-headless`, trong khi requirements yêu cầu `opencv-python-headless>=4.10,<5`. Không khẳng định môi trường tương đương. Không đổi đánh giá đã lưu, không chạy lại tiền xử lý. Giải quyết trong môi trường có kiểm soát, không âm thầm sửa yêu cầu theo máy hiện tại.
- Quét JSONL nghiêm ngặt từng dòng toàn kho trước đó báo 22 tệp lịch sử/lưu trữ dùng dạng cũ. Chúng không phải đầu vào v2 đang dùng và không được sửa; cảnh báo dạng JSONL không chứng minh nội dung lịch sử hỏng.
- git diff --check trước đó báo khoảng trắng cuối dòng Markdown trong tài liệu ngữ cảnh. Đây là cảnh báo định dạng, không phải lỗi dữ liệu/xếp hạng; DECISION_LOG không đổi lúc đó có thể còn hai cảnh báo trước đó. Phiên bảo trì này không cho phép dọn khoảng trắng đồng loạt/nâng phiên bản tài liệu không đổi.
- Thư mục làm việc Git có thay đổi chưa ghi; lúc kiểm tra chưa có tệp đưa vào vùng chuẩn bị. Có thể tạo bản Git/đẩy mốc cục bộ nhưng chưa xác lập đẩy từ xa thành công, chạy bản tải mới hoặc tái lập toàn bản phát hành.
- Tại thời điểm này chưa tạo bản kê đầy đủ lần chạy hoặc tệp khóa thư viện. Không chạy thí nghiệm RQ1a/RQ1b/thống kê/độ đầy đủ mới vì thay đổi bảo trì.

Tiếp theo: rà soát/đưa trạng thái v2 nhất quán vào vùng chuẩn bị, gồm truy vấn hiện tại và tập/tệp khóa/Gold phụ thuộc; giữ thông tin truy vết mã/cấu hình/đầu vào/đầu ra, kiểm tra kho từ xa và nhất quán môi trường trước giai đoạn thí nghiệm tiếp theo. Không bỏ truy vấn hiện tại khi ghi bản Git cho khóa ghim mã băm của chúng.

---

## 37. Chạy RQ1b, phân tích lỗi và kiểm định — Trạng thái 2026-09-21, cập nhật hoàn tất 2026-10-06

### Hoàn tất thí nghiệm

RQ1b hoàn tất trên cùng bộ v2 ghim mã băm với RQ1a; chỉ đổi nguồn gốc ứng viên Gold→Extracted. Dùng `src.pipeline.run` và ghi đè trong bộ nhớ `RERANK_PROVENANCE_MODES=("extracted",)`, `RUN_EVALUATION=False`, sau đó bộ đánh giá chung ghi vào thư mục RQ1b riêng. Không sửa `config.py`, không chạy truy hồi, tiền xử lý hoặc chia đoạn.

Bản kê ghi mã băm đầu vào/mã/đầu ra, bản Git, phiên bản Python, ghi đè bộ nhớ, kết quả kiểm tra, hạn chế:

```text
data/output/rq1/rq1b/v2/rq1b_run_manifest.json
```

### Bộ kết quả phân tích lỗi đã tạo và kiểm tra

Mã tạo:

```text
src/evaluation/rq1b_analysis.py
```

Lệnh gọi:

```powershell
python -m src.evaluation.rq1b_analysis
```

Mã tạo từ chối ghi đè bộ kết quả đã tồn tại; tính mã băm toàn bộ đầu vào chuẩn trước/sau, ghi qua thư mục tạm và chỉ công bố sau kiểm tra. Bản chuẩn hóa diễn đạt/cấu trúc đã đạt các kiểm tra, chốt ở cấp bộ kết quả với tên `rq1b_error_analysis_v2`.

Đầu ra:

```text
data/output/rq1/rq1b/v2/error_analysis/
├── chunk_provenance_comparison.jsonl  # 841 đoạn duy nhất
├── gold_pair_error_audit.jsonl        # 97 cặp truy vấn–đoạn Gold trong tập
├── per_query_transitions.jsonl        # 65 truy vấn có bằng chứng trong tập ứng viên
├── representative_cases.jsonl         # 8 trường hợp
├── statistical_tests.json
├── summary.json
└── manifest.json
```

Kiểm tra đạt:

- Mã băm đầu vào vẫn khớp bộ nguồn RQ1b.
- Mã băm đầu ra trong bản kê đều khớp.
- Phân tích JSON/JSONL và số bản ghi dự kiến đạt.
- 22 đoạn ưu tiên duy nhất có `REVIEWED_EXISTING_EVIDENCE`, dựa trên Gold/ghi chú PDF do người dùng cung cấp, văn bản/ngữ cảnh bảng nguồn đã chốt và truy vết mã hiện tại.
- Không sửa Gold chuẩn, bản dữ liệu Extracted, truy vấn, tập hoặc xếp hạng.
- Không chạy lại truy hồi, Hard/Soft hoặc đánh giá trong tạo phân tích lỗi.

Diễn giải cơ chế lỗi có giới hạn rõ. Triển khai hiện tại tái hiện một số cơ chế: từ chối vai trò ngày, thiếu ngữ cảnh tiêu đề tại đoạn, làm phẳng tiêu đề nhiều hàng, giữ loại báo cáo từ mục trước và thiếu truyền kỳ so sánh. Nhãn mô tả khác biệt nguồn gốc quan sát được hoặc cơ chế tái hiện bằng triển khai hiện tại, không xác lập nguyên nhân lịch sử tại thời điểm tạo dữ liệu. Khi thiếu dấu vết/nhật ký đồng thời với lần tạo, chưa thể xác lập đầy đủ nguyên nhân lịch sử.

### Kiểm định thống kê

Dùng giá trị ghép cặp trên cùng 65 truy vấn có bằng chứng trong tập. Nhóm chính gồm Hard Gold so với Hard Extracted và Soft Gold so với Soft Extracted qua năm chỉ số. Nhóm phụ gồm Hard Extracted so với Soft Extracted và từng phương pháp Extracted so với BM25. Dùng McNemar chính xác cho Hit nhị phân; hoán vị ghép cặp Monte Carlo và bootstrap ghép cặp dùng hạt giống cố định, 20,000 lần lấy mẫu. Khoảng tin cậy bootstrap ghép cặp 95% chưa điều chỉnh; ý nghĩa thống kê theo giá trị p điều chỉnh Holm riêng từng nhóm. Các nhóm được định nghĩa cho phân tích hậu nghiệm này, không được mô tả là đã đăng ký trước nghiên cứu.

Kết quả chính sau điều chỉnh:

- Hard Gold so với Hard Extracted: RR, nDCG@5, Hit@1, Hit@5, Recall@5 có ý nghĩa sau Holm.
- Soft Gold so với Soft Extracted: chỉ nDCG@5 có ý nghĩa sau Holm; bằng chứng sau điều chỉnh chưa đủ cho RR, Hit@1, Hit@5, Recall@5 tại alpha 0.05.

Kết quả chỉ hỗ trợ kết luận ghép cặp trên bộ/tập con cố định này; tự nó không xác lập tầm quan trọng thực tế, khái quát bên ngoài, ưu thế phương pháp phổ quát hoặc độ đầy đủ RQ2.

### Công việc còn lại ở thời điểm ghi nhận

```text
[x] Chạy RQ1b có kiểm soát
[x] Bản kê lần chạy RQ1b
[x] Chỉ số tổng hợp/từng truy vấn và chẩn đoán
[x] Chốt diễn đạt/cấu trúc phân tích lỗi (rq1b_error_analysis_v2)
[x] Rà soát 22 đoạn ưu tiên duy nhất từ bằng chứng hiện có
[x] Kiểm định ghép cặp và giá trị p đã điều chỉnh
[x] Tạo sáu cặp hình phân tích lỗi từ tệp đã kiểm tra
[ ] Đưa đầu ra/mã/tài liệu RQ1b vào vùng chuẩn bị và ghi bản Git
[ ] Kiểm tra đẩy từ xa/tái lập bản tải mới
[ ] Viết Kết quả/Thảo luận RQ1b
[ ] Giải quyết thư viện môi trường không khớp
[ ] Chốt thiết kế RQ2 chính xác
```

Trạng thái Git lúc tạo bộ kết quả vẫn có thay đổi chưa ghi vì đầu ra RQ1b, bộ phân tích và mã tạo chưa được theo dõi. Tạo tệp không đồng nghĩa đã ghi bản Git/đẩy.

---

## 38. Thay đổi phiên gần nhất — 2026-10-06

### Thay đổi đã hoàn tất

- Mở rộng `plot_evaluation.py` với chế độ độc lập `--error-analysis-dir`, giữ `--evaluation-dir`.
- Thêm kiểm tra chỉ đọc bảy tệp phân tích lỗi RQ1b: số bản ghi, mã/cặp duy nhất, tổng khác biệt theo trường, bảo toàn cặp Gold của Hard, thành viên truy vấn mất toàn bộ Gold, số đoạn ưu tiên, cấu trúc giá trị p/khoảng tin cậy và mã băm đầu ra trong bản kê.
- Tạo và xem trực quan sáu hình phân tích lỗi RQ1b, mỗi hình PNG 300 dpi/PDF véc-tơ, tại `data/output/rq1/rq1b/v2/error_analysis/figures/`.
- Chạy lại kiểm tra vẽ: 841 đoạn, 341 khác biệt, 97 cặp Gold, Hard giữ 49/loại 48, 21 truy vấn mất toàn bộ Gold, 22 đoạn ưu tiên duy nhất, 65 truy vấn kiểm định ghép cặp. PASS; SHA256 cả bảy tệp nguồn không đổi trong vẽ.
- Không sửa truy vấn, tập đã chốt, nhãn Gold, bản dữ liệu Extracted, xếp hạng hoặc chỉ số đánh giá. Không chạy truy hồi, tiền xử lý, Hard, Soft, đánh giá.

### Đã hoàn tất chuẩn hóa diễn đạt

- Bỏ khẳng định đăng ký trước không có căn cứ khỏi bộ kết quả khoa học. Mô tả rõ nhóm so sánh chính/phụ được định nghĩa cho phân tích hậu nghiệm.
- Báo cáo khoảng tin cậy qua `unadjusted_paired_bootstrap_95_ci_mean_difference`, nói rõ bootstrap ghép cặp 95% chưa điều chỉnh. Ý nghĩa vẫn dựa trên giá trị p điều chỉnh Holm riêng từng nhóm.
- Khóa phân tích lỗi chuẩn dùng `mechanism_status`, `mechanism_items`, `observed_or_reproduced_mechanism_label_counts_overlapping`; mã đọc khóa cũ chỉ là nhánh tương thích rõ ràng.
- Nguyên nhân lịch sử tại thời điểm tạo vẫn chưa xác lập khi thiếu dấu vết đồng thời. Hình 15 ghi trực tiếp giới hạn này.
- Mã tạo, cả bảy tệp phân tích lỗi, bản kê và sáu cặp hình được tạo/kiểm tra lại từ đầu vào xếp hạng/đánh giá đã chốt.

### Các đại lượng khoa học không đổi sau chuẩn hóa

- Vẫn có 841 đoạn duy nhất, 341 khác biệt, 322 khác biệt kỳ bằng chứng, 97 cặp Gold, Hard Extracted giữ 49/loại 48, 65 truy vấn có bằng chứng trong tập và 21 truy vấn mất toàn bộ Gold.
- Tổ hợp trường bị loại vẫn là 39 chỉ `evidence_periods`, 9 `evidence_periods+statement_type`.
- Hạt giống vẫn 20260921, số lần lấy mẫu vẫn 20,000.
- Hard Gold→Extracted vẫn có ý nghĩa sau Holm ở 5/5 chỉ số. Soft chỉ ở nDCG@5; không có ý nghĩa không đồng nghĩa tương đương hoặc chứng minh không có tác động.
- Mọi trung bình, khoảng tin cậy, giá trị p thô, p điều chỉnh Holm, quyết định ý nghĩa đều khớp chính xác bộ trước sửa diễn đạt.
- Không chạy lại truy hồi, tạo ứng viên, xếp hạng Hard/Soft hoặc đánh giá xếp hạng. SHA256 xác nhận đầu vào khoa học chuẩn giữ nguyên từng byte.

Chuẩn hóa diễn đạt RQ1b đã hoàn tất. Tái lập Git/bản phát hành chưa hoàn tất cho đến khi ghi bản Git/đẩy và kiểm tra bản tải mới.

### Trạng thái kho mã quan sát ngày 2026-10-06

```text
HEAD: 17f28c93b04b41636d66eb0168a4971dda8a1cc6
Đầu ra/phân tích lỗi/mô-đun RQ1b và CURRENT_STATE: sửa/thêm đã đưa vào vùng chuẩn bị
plot_evaluation.py: đã sửa, chưa đưa vào vùng chuẩn bị
Hình phân tích lỗi: chưa được theo dõi
prompt.md: chưa được theo dõi; chưa xác định mục đích/nguồn gốc trong phiên này
Ghi bản Git/đẩy/kiểm tra bản tải mới: chưa hoàn tất
```

Không xóa hoặc ghi bản Git cho `prompt.md` chỉ theo cập nhật này; chưa biết vai trò, cần người dùng xác nhận hoặc kiểm tra nội dung độc lập.

---

## 39. Tổ chức lại thư mục đầu ra — 2026-10-09

Đầu ra RQ1 tại `data/output/rq1/`: kết quả Gold ở `rq1a/v1`, `rq1a/v2`; kết quả Extracted và phân tích so sánh có kiểm soát ở `rq1b/v2`; tập/tệp khóa/kiểm tra chung ở `shared`. Tại thời điểm này, RQ2 vẫn ở `data/output/rq2/`.

Đây là bố cục lịch sử ngày 2026-10-09. Câu về vị trí RQ2 phía trên được thay thế bởi di chuyển lưu trữ rõ ngày 2026-10-11 ở mục 41, không mô tả vị trí lịch sử RQ2 hiện tại.

Bằng chứng theo phương pháp chia vào `rq1a/v2/method_evidence` (Gold), `rq1b/v2/method_evidence` (Extracted). Bản kê/README gốc cho bốn phương pháp còn ở `shared/method_evidence`.

Di chuyển chỉ đổi đường dẫn: 73 tệp RQ1 có SHA-256 giữ nguyên; năm tệp kiểm tra RQ2 giữ vị trí/mã băm. Không chạy truy hồi, xếp hạng Hard/Soft, đánh giá chỉ số hoặc tạo hình. Tham số, truy vấn/nhãn Gold, byte của tập/tệp khóa đã chốt không đổi.

Đã cập nhật đường dẫn đang dùng trong config.py và mã phân tích/xuất bằng chứng. Tham chiếu đường dẫn trong tài liệu này trỏ đến nơi đã chuyển. Bản kê lần chạy lịch sử, mã băm mã/cấu hình, chuỗi đường dẫn trong khóa giữ ý nghĩa lúc tạo; ánh xạ từng tệp nằm tại `data/output/relocation_manifest_20261009.json`. Đường dẫn đầu ra gốc D022 là vị trí lịch sử; quyết định bộ đánh giá/tính điểm không đổi do di chuyển.

Xem `data/output/README.md` để biết bố cục hiện tại và hướng dẫn chỉ đọc. Không khẳng định ghi bản Git/đẩy qua việc tổ chức này.

---

## 40. Phê duyệt cuối, ghép và chốt yêu cầu RQ2 — 2026-10-11

Phần này ghi trạng thái khi chốt yêu cầu ngày 2026-10-11. Tiến độ hỗ trợ đã thay đổi sau đó; xem mục 42, không dùng các câu “chưa bắt đầu” ở đây làm trạng thái hiện tại.

Kiểm tra ngữ nghĩa 87 truy vấn xác định 69 READY và 18 truy vấn khó. v3 nhóm khó chốt 16 yêu cầu đủ điều kiện, hai loại trừ Q051/Q058. Gán nhãn nhóm READY tạo 64 bản nháp có AI hỗ trợ và năm trường hợp chờ phân xử. Người dùng phân xử rõ, duyệt Q065 sau xác minh bố cục PDF, loại Q031/Q050/Q062/Q085; bước này không tự duyệt 64 bản nháp. Chỉ dẫn cuối riêng của người dùng duyệt rõ toàn bộ 64 còn lại trước ghép chuẩn.

Bản yêu cầu v1 cuối:

| Tập truy vấn / gán nhãn | Số lượng |
|---|---:|
| Truy vấn RQ1 chuẩn, không đổi | 87 |
| Truy vấn RQ2 đủ điều kiện, tất cả HUMAN_APPROVED | 81 |
| Loại trừ ngữ nghĩa RQ2, tất cả HUMAN_APPROVED_EXCLUSION | 6 |
| Đơn vị bằng chứng bắt buộc đếm từ bản ghép chuẩn | 155 |
| Đơn vị NUMERIC_FACT / NARRATIVE_ASSERTION | 117 / 38 |
| Chưa giải quyết / chờ phân xử / bản nháp trong yêu cầu chuẩn đủ điều kiện | 0 / 0 / 0 |

Mã bị loại: Q031, Q050, Q051, Q058, Q062, Q085. Tập đủ điều kiện và tập loại không giao nhau, bao phủ cả 87 mã chuẩn đúng một lần. Loại trừ giữ yêu cầu null, không đổi truy vấn/Gold/thành viên ứng viên RQ1.

Đường dẫn/mã băm chuẩn:

| Tệp | SHA-256 |
|---|---|
| `data/queries/queries.jsonl` | `970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc` |
| `data/gold/rq2/query_requirements.jsonl` | `688b69b4a74353f282fa6cad82858dfd483aab93999f1ea98008c691e26252e3` |
| `data/gold/rq2/rq2_exclusions.jsonl` | `b7fff78e252058cf0f620af07e43e19976403e49a2f1e29c6571af074a90669d` |

`data/gold/rq2/manifest.json` có trạng thái FROZEN, `query_requirements_final=true`, `support_mapping_final=false`, `evaluation_ready=false`. Không có nghĩa toàn thí nghiệm RQ2 hoặc Gold hỗ trợ đã hoàn tất.

Q065 giữ đúng hai toán hạng NUMERIC_FACT: doanh thu thuần mã 10, tổng lợi nhuận sau thuế mã 60, quý II/2026, HPG hợp nhất, VND; phép toán RATIO và truy vết xác minh trang PDF 6. Không tạo đơn vị kết quả tỷ lệ. Giữ 16 tập yêu cầu đủ điều kiện đã chốt và quy tắc đã duyệt. Chỉ dọn diễn đạt được phép: ghi chú Q017/Q030 giữ cảnh báo số liệu OCR; Q073 làm rõ báo cáo riêng, không đổi ngữ nghĩa LOOKUP một đơn vị. Duyệt yêu cầu không chứng nhận số liệu OCR.

Kiểm tra chốt/đọc lại đạt: mã, số phê duyệt, loại trừ null, mã/loại/số đơn vị, nội dung truy vấn chuẩn, giữ nguồn/phép toán, mã băm đầu ra. Chốt cuối giữ nguyên 120 tệp hiện có được bảo vệ; chỉ cập nhật README/chỉ mục hiện hành. Bằng chứng chốt tại `data/gold/rq2/audit_trail/requirement_merge/finalization_report.md` và `finalization_manifest.json`.

Ánh xạ hỗ trợ, độ đầy đủ trong tập ứng viên, đánh giá RQ2 chưa bắt đầu. Chưa tạo `unit_support.jsonl`. Không chạy truy hồi, xếp hạng Hard/Soft, chỉ số, kiểm định hoặc thí nghiệm khi chốt yêu cầu. Chính sách hỗ trợ/bao phủ cụ thể và K vẫn cần đặc tả/chốt riêng.

---

## 41. Lưu dữ liệu chuẩn và lịch sử kiểm tra RQ2 — 2026-10-11

Bố trí truy vết trong mục này là lịch sử; `audit_trail/` đã được dọn theo yêu cầu người dùng. Quy tắc và tệp gán nhãn hiện tại xem mục 42 và D025.

Theo yêu cầu rõ của người dùng, toàn bộ 34 tệp đầu ra RQ2 hiện có cùng thư mục chuyển từ `data/output/rq2/` sang `data/gold/rq2/audit_trail/`. Thư mục đầu ra giữ lại và trống. Cả 34 mã băm khớp; 83 tệp được bảo vệ, gồm ba tệp dữ liệu/bản kê chuẩn RQ2, không đổi. Không xóa/viết lại tệp lịch sử. README lưu trữ, chỉ mục hiện tại, bản kê di chuyển mới ghi nhận việc này.

`audit_trail/` không phải dữ liệu chuẩn dù dưới `data/gold/rq2/`. Mã phía sau phải đọc các tệp chuẩn cấp đầu được chỉ tên rõ, không tìm đệ quy trong lưu trữ/bản nháp. Trạng thái lịch sử, mã băm nguồn/mã/đường dẫn gốc là bản ghi truy vết, không phải Gold hiện tại. Tra đường dẫn đầu ra RQ2 cũ qua `data/gold/rq2/audit_trail/relocation_manifest.json`; dùng `current_artifact_index.json` cho vị trí hiện tại. Mã tạo lịch sử còn đường dẫn làm việc RQ2 gốc; chuyển đường dẫn không cho phép chạy lại.

Bốn tệp trước trực tiếp dưới `data/gold/` hiện ở `data/gold/rq1/`:

- `candidate_annotations.jsonl`.
- `candidate_provenance.jsonl`.
- `gold_evidence.jsonl`.
- `candidate_provenance.before_statement_taxonomy_migration.jsonl`: bản sao lịch sử, không phải Gold đang dùng.

SHA-256 không đổi. Đã cập nhật đường dẫn đang dùng trong `config.py`, `src/evaluation/rq1b_analysis.py`, `src/evaluation/export_method_evidence.py`, `scripts/rq2_b2a_resolution.py`, `scripts/annotate_ready_query_requirements.py`. Luồng xử lý/Hard/Soft đọc qua cấu hình mới. Kiểm tra cú pháp năm tệp Python và tồn tại ba đường dẫn Gold đang dùng đạt; TOP_N=30, SOFT_LAMBDA=0.5 không đổi. Bộ kết quả RQ1/RQ2, dữ liệu truy vấn/đoạn (116 tệp bảo vệ) giữ mã băm.

Ánh xạ tệp/mã tại `data/output/gold_relocation_manifest_20261011.json`. Cấu hình sao lưu cũ và bản chuyển đổi không đổi. Bản kê đã chốt cố ý giữ đường dẫn/mã băm mã tại lúc tạo; tra bốn thay đổi đường dẫn Gold bằng bản kê di chuyển, không âm thầm sửa thông tin truy vết. Không chạy lại truy hồi, xếp hạng, đánh giá hoặc gán nhãn; không khẳng định đã ghi bản Git/đẩy/kiểm tra bản tải mới.

---

## 42. Tiến độ gán nhãn hỗ trợ RQ2 — ghi nhận 2026-10-19, kiểm tra lại 2026-10-25

Đếm trực tiếp lại từ các tệp đang làm việc ngày 2026-10-25, không suy ra hoàn tất từ tên tệp hoặc vị trí dưới `data/gold/`. Chỉ cập nhật tài liệu; không sửa annotation hoặc chạy thực nghiệm.

### Phạm vi và số lượng

Yêu cầu đã chốt vẫn là 81 truy vấn, 155 đơn vị; sáu query loại trừ Q031, Q050, Q051, Q058, Q062, Q085 không thay đổi. Tệp `pair_support_review.jsonl` có đủ 4.650 cặp đơn vị–ứng viên, mỗi đơn vị 30 ứng viên, không trùng khóa. Các khóa query/unit/display/chunk khớp worklist khi đọc đúng hai dạng cấu trúc đang tồn tại; điều này không chứng nhận nội dung worklist đúng.

| Nội dung | Số lượng |
|---|---:|
| Cặp đã có `proposed_label` | 4.650 / 4.650 |
| Query đã điền nhãn cho toàn bộ cặp, kể cả nhãn cần rà soát | 81 / 81 |
| Cặp chưa nhập nhãn | 0 |
| Nhãn FULL / PARTIAL / NONE / NEEDS_REVIEW | 81 / 146 / 4.423 / 0 |
| Đơn vị đã nhập `human_support_sets`, chưa đồng nghĩa đã kiểm chứng xong | 155 / 155 |
| Lựa chọn có nhóm / lựa chọn rỗng `[]` / chưa kết luận `null` | 84 / 71 / 0 |

Cả 4.650 cặp có cùng tám trường đã thống nhất; `proposed_label`, `support_type` và `support_reason` đều không rỗng. Tệp có 4.650 khóa query–unit–chunk duy nhất. Không còn đơn vị có `human_support_sets=null`.

Không còn cặp mang nhãn `NEEDS_REVIEW`. Q026/U1/C27 và Q026/U2/C27 đã được chốt `PARTIAL/PARTIAL_SUPPORT`, với singleton C27 được phê duyệt là `DERIVED_SUPPORT` theo quy tắc miền v1.0.

### Tệp làm việc và quy tắc hiện hành

- Bộ quy tắc chuẩn cho annotation: `data/gold/rq2/rules/annotation_guideline.md` và `inference_rules.json`; bản hướng dẫn trong `support_annotation/` hiện khớp nguyên byte.
- `blinded_worklist.jsonl`: đọc câu hỏi, yêu cầu đơn vị, nội dung và ngữ cảnh ứng viên; không phải nơi nhập nhãn.
- `pair_support_review.jsonl`: nhập nhãn, loại hỗ trợ, lý do và nhận xét ở cấp cặp.
- `unit_support_draft.jsonl`: giữ nhóm gợi ý ở `support_sets`; lựa chọn người gán nhãn ở `human_support_sets`, căn cứ ở `review_note`. `null` là chưa kết luận; `[]` là người gán nhãn đã nhập lựa chọn không có nhóm đủ, vẫn cần rà soát tính đúng trước khi chốt.
- `needs_review.jsonl`: hiện có 91 mục (67 NO_DRAFT_SUPPORT_SET, 24 SOURCE_OR_SUPPORT_CHECK). Các mục Q009/U1, Q010/U1 và Q027/U1 đã được bỏ sau khi ánh xạ temporal được xác minh trực tiếp trên PDF; các mục còn lại vẫn cần rà soát nội dung.
- `inference_audit.json`: 17 trường hợp thuộc mười query Q001, Q005, Q017, Q026, Q041, Q069, Q079, Q080, Q082, Q089. Có biểu thức/quy tắc không đồng nghĩa đã chấp nhận nhóm, trừ khi kết luận được ghi rõ tại unit.
- `inference_rules.jsonl` và bản hướng dẫn đi kèm phục vụ đối chiếu; `annotate.json`, `evidence.json` là nguồn dựng còn giữ, không nhập kết quả song song.
- Temporal source eligibility được lưu tập trung tại `data/gold/rq2/source_eligibility/`. Đây vẫn là worklist và draft method-isolated, chưa được kiểm tra độc lập lần hai hoặc freeze thành Gold chính thức; vị trí lưu không thay đổi trạng thái này.

Quy trình giản lược không yêu cầu nhật ký/phê duyệt riêng hoặc `human_decision` trong needs_review và inference_audit. Căn cứ cặp ở `support_reason`; kết luận lựa chọn nhóm ghi một lần tại unit. Không tự đóng nghi vấn chỉ vì trường đã được điền. Nhóm VÀ/HOẶC, hỗ trợ tái dựng/suy ra và giới hạn OCR/PDF tuân theo bộ quy tắc hiện hành; không sửa ứng viên cố định hoặc bổ sung toán hạng từ PDF.

### Điểm cần xử lý trước khi chốt

Lỗi `Worklist differs from surviving evidence/requirements` đã được sửa theo yêu cầu người dùng: khôi phục riêng 180 bản ghi Q067–Q069 từ bộ dựng nguồn còn giữ, bổ sung đúng câu hỏi/đơn vị/chunk/ngữ cảnh. Định danh query/unit/display/chunk và thứ tự được giữ nguyên; 4.470 dòng còn lại cùng các dòng trống phân cách giữ nguyên byte ở thời điểm sửa cấu trúc. Lệnh chỉ đọc `python -B -X utf8 scripts/rebuild_rq2_annotation_files.py --check` được chạy lại ngày 2026-10-25 và PASS với 4.650 pair rows, 155 unit rows, 0 blank pair labels. Lần kiểm tra này không chạy lệnh dựng lại, không sửa nhãn, lựa chọn nhóm hoặc nội dung nguồn cố định.

Q067–Q069 hiện không còn nhãn cặp trống. Phân bố ba query này là: Q067 có 60 `NONE`; Q068 có 2 `FULL`, 58 `NONE`; Q069 có 6 `PARTIAL`, 54 `NONE`. Toàn bộ 155 unit đã có lựa chọn, nhưng vẫn cần rà soát 91 mục review còn lại và kiểm tra tính đầy đủ của singleton/nhóm kết hợp/nhóm thay thế trước khi freeze. Kiểm tra kỹ thuật đạt không chứng nhận Gold hỗ trợ đã hoàn tất.

Chưa tạo `data/gold/rq2/unit_support.jsonl`. Bản kê chuẩn vẫn ghi `support_mapping_final=false`, `evaluation_ready=false`; chưa chạy đánh giá cấp tập hoặc thí nghiệm RQ2. Không đồng nhất số lựa chọn rỗng với tỷ lệ thiếu bằng chứng hay bất kỳ metric nào. D025 ghi nhận quy trình làm việc giản lược và vị trí hiện tại, thay phần quy ước lưu truy vết cũ của D024; không thay yêu cầu đã chốt theo D023.

---

## 43. Trạng thái RQ1c và hợp nhất artifact — 2026-10-25

### Phạm vi và tính toàn vẹn

RQ1c dùng frozen BM25 Top-30 pool gồm 87 queries, 2.610 query–candidate pairs và 841 unique candidates: 345 `table_row`, 496 `text`. Không chạy lại chunking hoặc BM25; không sửa PDF, pool, lock, Gold labels, matcher hoặc kết quả RQ1 cũ.

| Artifact | SHA-256 | Trạng thái |
|---|---|---|
| Frozen candidate pool | `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f` | không đổi trước/sau |
| Frozen candidate lock | `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be` | không đổi trước/sau |

Trong 841 candidates có 322 temporal mismatches: 188 `EMPTY`, 41 `PARTIAL`, 93 `REPRESENTATION`. Phạm vi hiệu chỉnh hiện tại là 92 `table_row` temporal mismatches; `text` candidates nhận `SKIP`.

### Implementation và kết quả

Hai baseline và SG-STR dùng cùng khâu định vị dòng số liệu gốc đã làm sạch; vì vậy B1/B2 là conditional comparison, không phải hai pipeline PDF độc lập hoàn toàn. Inference không dùng query text, query periods, Gold provenance hoặc Gold relevance để suy period. Gold chỉ được mở sau khi inference hoàn tất, được ghi/hash và vượt qua integrity gate.

| Phương pháp | Sửa đúng / 92 | Sửa sai candidate vốn đúng | Correct sau / 345 | Hard MRR / 65 | Soft MRR / 65 |
|---|---:|---:|---:|---:|---:|
| Original Extracted | 0 | 0 | 253 | 0,606923 | 0,714640 |
| OCR và quy tắc thời gian | 1 | 0 | 254 | 0,606923 | 0,714640 |
| Tái dựng cấu trúc bảng | 19 | 0 | 272 | 0,622308 | 0,715922 |
| SG-STR | 37 | 0 | 290 | 0,706923 | 0,719256 |

SG-STR final có 496 `SKIP`, 160 `KEEP_VERIFIED`, 37 `RECONCILE`, 148 `ABSTAIN`. Phiên bản trước hai kiểm tra an toàn có 41 reconciliations, gồm 37 sửa đúng và 4 false corrections. Kiểm tra phạm vi tiêu đề cha và kiểm tra xung đột kỳ thời gian chuyển bốn ca sai sang `ABSTAIN` mà không làm mất ca sửa đúng.

Ba mươi bảy corrected chunks ảnh hưởng 80 query–candidate pairs thuộc 30 queries; 37 pairs đổi temporal compatibility, 19 chuyển `FILTERED_TO_KEPT`, 0 chuyển ngược lại. Trong 19 pairs được giữ mới có 10 Gold và 9 non-Gold. Hard Gold-pair survival tăng từ 49/97 lên 59/97.

Unit/integrity suite cuối của hai baseline đạt 30/30. Mỗi baseline tạo đúng 841 records, 841 unique IDs và 496 `SKIP`; 84/84 source pages được xử lý. B1 complete reconstruction 159/345, B2 189/345.

### Artifact đang giữ

- Khảo sát và implementation SG-STR: `data/gold/rq1/rq1c_audit/`.
- Mã nguồn, cấu hình, cache OCR, full inference, evaluation data, manifests, figures và báo cáo cuối: `data/output/rq1/rq1c/`.
- Báo cáo tổng hợp duy nhất ở cấp thư mục RQ1c: `data/output/rq1/rq1c/RQ1C_FINAL_REPORT.md`.
- Các báo cáo milestone/development/downstream riêng và output trùng hoặc đã bị full run thay thế đã được hợp nhất rồi loại bỏ. Manifest hiện hành chỉ tham chiếu file còn tồn tại và giữ hash lịch sử của artifact đã loại trong metadata consolidation.

### Giới hạn và việc tiếp theo

- `UNKNOWN`: chưa có PDF/query holdout độc lập; tám PDF hiện tại đều đã tham gia khảo sát hoặc phát triển.
- `UNKNOWN`: Gold chỉ có period set cấp candidate, chưa có `value_index → column → period` để xác minh mọi alignment cấp giá trị.
- `UNKNOWN`: precision, coverage, ranking gain, trọng số và threshold có giữ được trên doanh nghiệp/kỳ/layout mới hay không.
- Tập độc lập và protocol tối ưu trọng số/threshold mới là kế hoạch; quy mô, thành phần và cấu hình cuối chưa được xác định.

### Trạng thái repository và quyền xuất bản

Nhánh hiện tại là `main`, HEAD quan sát là `bd1098d`. Working tree có `.gitignore` đã sửa, hai tệp Word tracked hiện hiển thị deleted vì người dùng chủ động chuyển chúng ra nơi lưu trữ, cùng hai thư mục RQ1c chưa được theo dõi. `.gitignore` đã thêm `~$*.docx` để bỏ qua Office lock files. Người dùng sẽ tự commit và push thủ công; trợ lý không commit hoặc push kể cả khi có yêu cầu nhắc lại, mà chỉ ghi chú để người dùng thực hiện.

---

## 44. Làm rõ PDF-assisted adjudication và tác động support RQ2 — 2026-10-27

Quy tắc RQ2 hiện tách `SOURCE_VERIFIED` khỏi `REPRESENTATION_FULL`. PDF được dùng để xác minh sự thật nguồn, OCR và bố cục, nhưng không bù kỳ hoặc tiêu đề cha bị thiếu để biến candidate thành `FULL`. Candidate đúng giá trị nhưng thiếu ngữ nghĩa kỳ bắt buộc giữ `PARTIAL`. Đánh giá sau này cần tách `representation_support_sets` khỏi `source_eligible_sets` có điều kiện; output phương pháp khôi phục đúng kỳ được chấm ở lớp usable/representation-aware mà không làm Gold thay đổi theo phương pháp.

Rà toàn bộ 4.650 pair annotations, tập trung 80 cặp FULL và đọc lại 28 cặp FULL có structured temporal mismatch. Xác nhận một cặp hiện trái quy tắc mới: Q002/U1/C28 đang `FULL` và là singleton support dù candidate chỉ giữ YEAR lặp, còn liên kết Q1 đến từ PDF. Hai mươi bảy cặp còn lại giữ duration/date semantics trong chính raw text hoặc `table_title`, nên không có căn cứ hạ nhãn từ refinement này.

Q011/U1/C19 đã là `PARTIAL`, phù hợp quy tắc mới. Người dùng xác nhận PDF rằng hai cột đầu là Q2 và hai cột sau là lũy kế H1; xác minh này thiết lập source truth nhưng không làm biểu diễn gốc đầy đủ.

Đã áp dụng adjudication biểu diễn: Q002/U1/C28 đổi `FULL→PARTIAL`; Q017/U1/C21 được phê duyệt singleton `DERIVED_SUPPORT`; Q056/U2/C02 và Q068/U2/C29 là `FULL`; Q077/U1/C23 là `PARTIAL` có source eligibility temporal duy nhất nhưng không còn nằm trong representation support; Q083/U1/C26 là `NONE`. Cuối cùng Q026/U1–U2/C27 được chốt `PARTIAL`, với singleton C27 là `DERIVED_SUPPORT` theo BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES 1.0; lỗi dấu phân nhóm U2 đã được PDF xác minh. Ngày 28/10/2026, PDF xác nhận thêm Q009/U1/C13 (`value_index=0 → 2026-Q2`), Q010/U1/C03 (`value_index=2 → 2026-H1`) và Q027/U1/C17 (`value_index=0 → 2026-Q1`). Q009 giữ nhóm representation C13+C16; Q010 và Q027 có representation support rỗng và singleton chỉ thuộc lớp source eligibility có điều kiện. Phân bố pair hiện tại là FULL/PARTIAL/NONE/NEEDS_REVIEW = 81/146/4.423/0; 82 unit có nhóm representation không rỗng, 73 unit chọn `[]`, không còn unit `null`; `needs_review.jsonl` còn 91 bản ghi. Các nhãn pair và unit support này được giữ độc lập với output SG-STR.

Ngày 28/10/2026, lớp source eligibility cũ và smoke test có tham chiếu output phương pháp đã bị loại bỏ. Quy trình mới hiện tạo worklist từ toàn bộ 146 cặp `PARTIAL`, không lọc bằng kết quả phương pháp, rồi đối chiếu candidate–requirement–PDF. Sau audit temporal-only nghiêm ngặt, draft ghi 13 cặp `ELIGIBLE_UNIQUE_TEMPORAL_MAPPING` thuộc 11 chunks và 133 cặp `INELIGIBLE_NOT_TEMPORAL_ONLY`; không có unresolved. Sáu pair `text` của Q039, Q069, Q079 và Q080 bị hạ khỏi danh sách dương vì raw candidate không giữ đơn vị VND bắt buộc, nên thiếu sót không chỉ là temporal mapping. Q017/U1/C21 và Q026/U1–U2/C27 thuộc nhóm âm vì cần suy luận ngoài temporal mapping; Q077/U1/C23 thuộc nhóm dương với `value_index=0 → Q2/2025`. Vì cùng người adjudicate đã từng tiếp xúc với kết quả phương pháp, manifest bắt buộc `independent_second_review_required=true` và `official_gold_ready=false`. Chưa chạy metric hay so sánh phương pháp trên draft này.
## Final schema cleanup and pool re-lock — 2026-11-02

- Removed six unused parsing-time diagnostics from persisted active chunk/candidate contexts: `layout_confidence`, `geometry_confidence`, `structure_confidence`, `geometry_score`, `structure_score`, and `table_quality_score`.
- Retained `lexical_score` and `base_score` because the frozen BM25 pool validator and Soft reranker use them.
- No RQ2 Gold/annotation record contained the removed fields, so those records were not rewritten.
- Pool invariants remain 87 queries, 2,610 query–candidate pairs and 841 unique candidate chunks; chunk IDs, membership, rank order, BM25 scores, provenance and labels are unchanged.
- New final hashes: chunks `8367312300443b7aaf5204d8c540be2f8bac26c768f58152c23183118efc7a84`, pool `0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678`, lock `68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a`, candidate provenance `8ec3f85d255e547c2322970f89fb6c2dccc0f80090c0c7de08eec050c33a7061`.
- Historical experiment hashes remain historical. Current RQ1c/RQ2 manifests contain an explicit schema binding and do not claim that metrics were rerun.
- Migration and rollback evidence: `data/migrations/final_schema_cleanup_20261102/manifest.json` and its `pre_cleanup/` subtree.

\n
