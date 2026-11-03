# DECISION_LOG.md

**Dự án:** Đồ án tốt nghiệp
**Phiên bản nhật ký:** 1.8
**Cập nhật lần cuối:** 2026-11-02

> Không xóa quyết định cũ.
> Nếu quyết định không còn áp dụng, đổi trạng thái thành DEPRECATED và ghi rõ quyết định thay thế.
> Bản 1.8 bổ sung quyết định làm sạch schema lưu trữ và khóa lại pool; các quyết định RQ2 của bản 1.7 được giữ nguyên.

## Quy ước thuật ngữ và trạng thái

Trong tài liệu này, “dữ liệu chuẩn” là dữ liệu Gold đã được con người kiểm chứng; “dữ liệu trích xuất” là dữ liệu Extracted do chương trình tạo ra. “Thông tin nguồn gốc” mô tả doanh nghiệp, kỳ báo cáo, kỳ của bằng chứng, phạm vi báo cáo và loại báo cáo. “Chốt cố định” nghĩa là đã xác nhận phiên bản và không được âm thầm sửa đổi.

Tên phương pháp Hard/Soft, mã quyết định, tên trường dữ liệu, đường dẫn và mã trạng thái được giữ nguyên để đối chiếu với chương trình:

- `ACTIVE` — đang áp dụng.
- `TENTATIVE` — chưa chốt hoàn toàn.
- `OPTIONAL` — chỉ thực hiện nếu đủ thời gian.
- `DEPRECATED` — không còn áp dụng.

---

# Các quyết định đang áp dụng

## D001 — Hướng nghiên cứu hiện tại của khóa luận

**Ngày:** 2026-09-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Đề tài tập trung vào trích xuất và chuẩn hóa thông tin nguồn gốc bằng OCR từ báo cáo tài chính PDF, phục vụ xếp hạng bằng chứng và đánh giá mức độ đầy đủ của tập bằng chứng.

Hệ thống nhiều tác tử/LangGraph không phải đóng góp chính.

### Lý do

Trọng tâm là thông tin nguồn gốc của báo cáo tài chính, mức độ vững của kết quả xếp hạng khi thông tin này có lỗi và mức độ đầy đủ của bằng chứng.

### Ảnh hưởng

- **Dữ liệu:** cần tách thông tin nguồn gốc chuẩn và thông tin tự động trích xuất.
- **Cấu trúc dữ liệu:** quản lý rõ các trường thông tin nguồn gốc.
- **Thực nghiệm:** RQ1 và RQ2.
- **Trình bày:** không coi việc điều phối tác tử là điểm mới chính.

---

## D003 — Nguyên tắc cung cấp cùng thông tin

**Ngày:** 2026-08
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Hard và Soft nhận cùng thông tin nguồn gốc cho cùng một câu hỏi. Không cung cấp thêm siêu dữ liệu chuẩn riêng cho Soft.

### Lý do

Bảo đảm so sánh công bằng và có kiểm soát.

### Ảnh hưởng

- **Dữ liệu:** phải chốt cố định `required_fields`.
- **Cấu trúc dữ liệu:** Hard và Soft sử dụng cùng các trường nguồn gốc của câu hỏi.
- **Thực nghiệm:** khác biệt chỉ nằm ở cách sử dụng thông tin nguồn gốc.
- **Trình bày:** nêu rõ nguyên tắc cùng thông tin.

---

## D004 — Chốt cố định tập ứng viên

**Ngày:** 2026-08
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Tập ứng viên từ bước truy xuất ban đầu phải được chốt cố định trước khi so sánh phương pháp cơ sở, Hard và Soft.

### Lý do

Không trộn khác biệt của bước tạo ứng viên với khác biệt của bước xếp hạng lại.

### Ảnh hưởng

- **Dữ liệu:** dùng chung tập ứng viên.
- **Cấu trúc dữ liệu:** tập đã chốt là căn cứ chính thức cho quan hệ câu hỏi–ứng viên.
- **Thực nghiệm:** mọi phương pháp sử dụng cùng tập này.
- **Trình bày:** mô tả đây là thực nghiệm có kiểm soát.

---

## D005 — Tách lỗi tạo ứng viên khỏi lỗi xếp hạng lại

**Ngày:** 2026-08
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Nếu bằng chứng liên quan không nằm trong N ứng viên đầu đã chốt, đó là lỗi ở bước tạo ứng viên, không phải lỗi xếp hạng lại.

### Lý do

Bộ xếp hạng lại không thể phục hồi một ứng viên vốn không có trong đầu vào.

### Ảnh hưởng

- **Dữ liệu:** xác định câu hỏi nào có ứng viên liên quan trong tập.
- **Cấu trúc dữ liệu:** không thay đổi.
- **Thực nghiệm:** báo cáo cả toàn bộ câu hỏi và nhóm có bằng chứng liên quan trong tập ứng viên.
- **Trình bày:** không quy lỗi cho bộ xếp hạng lại khi bằng chứng nằm ngoài tập.

---

## D006 — Quy mô mỗi đợt rà soát gán nhãn

**Ngày:** 2026-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Khi rà soát lượng lớn nhãn, ưu tiên các đợt khoảng 40 bản ghi nếu phù hợp.

### Lý do

Dễ kiểm soát chất lượng và sửa lỗi.

### Ảnh hưởng

- **Dữ liệu:** không đổi cấu trúc.
- **Cấu trúc dữ liệu, thực nghiệm và trình bày:** không có thay đổi riêng.

---

## D007 — Chỉ yêu cầu PDF khi cần thiết

**Ngày:** 2026-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Không yêu cầu PDF cho mọi bản ghi. Chỉ yêu cầu PDF hoặc ảnh trang khi văn bản OCR hay bố cục đã trích xuất không đủ để xác minh.

### Lý do

Giảm công việc thủ công nhưng vẫn bảo vệ chất lượng dữ liệu chuẩn.

### Ảnh hưởng

- **Dữ liệu:** chỉ các bản ghi mơ hồ cần kiểm tra trực quan.
- **Cấu trúc dữ liệu:** không thay đổi.
- **Thực nghiệm:** bảo vệ chất lượng dữ liệu chuẩn.
- **Trình bày:** ghi rõ phương pháp gán nhãn.

---

## D008 — Cách hiểu ô số liệu trong bảng tài chính

**Ngày:** 2026-08 / 2026-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Một giá trị tài chính phải được hiểu cùng tên dòng, tên cột và giá trị ô.

### Lý do

Một con số riêng lẻ không có đủ ý nghĩa tài chính nếu mất ngữ cảnh dòng/cột.

### Ảnh hưởng

- **Dữ liệu:** bằng chứng chuẩn phải giữ ngữ cảnh ô.
- **Cấu trúc dữ liệu:** thông tin dòng/cột là thành phần quan trọng.
- **Thực nghiệm:** tránh gán nhầm bằng chứng là liên quan.
- **Trình bày:** nêu quy tắc gán nhãn bảng tài chính.

---

## D009 — Chuẩn hóa cấu trúc câu hỏi trước khi gán nhãn

**Ngày:** 2026-08 / 2026-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Nếu các đợt câu hỏi có cấu trúc khác nhau, chuẩn hóa trước khi gán nhãn.

### Lý do

Không để quy tắc gán nhãn phụ thuộc định dạng của từng đợt.

### Ảnh hưởng

- **Dữ liệu:** các bản ghi câu hỏi được chuẩn hóa.
- **Cấu trúc dữ liệu:** chỉ một cấu trúc câu hỏi đang áp dụng.
- **Thực nghiệm:** đầu vào nhất quán.
- **Trình bày:** hỗ trợ tái lập kết quả.

---

## D010 — Phân biệt nguồn gốc chuẩn và nguồn gốc trích xuất

**Ngày:** 2026-08
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Thông tin nguồn gốc chuẩn là dữ liệu tham chiếu được con người kiểm chứng. Thông tin nguồn gốc trích xuất do chương trình tự động tạo ra, có thể thiếu hoặc sai.

### Lý do

Phân biệt dữ liệu chuẩn với đầu ra của máy.

### Ảnh hưởng

- **Dữ liệu:** giữ hai cách biểu diễn nguồn gốc.
- **Cấu trúc dữ liệu:** dùng cùng các trường ngữ nghĩa khi có thể.
- **Thực nghiệm:** RQ1a và RQ1b.
- **Trình bày:** định nghĩa rõ Gold và Extracted.

---

## D011 — RQ2 sử dụng kết quả của RQ1

**Ngày:** 2026-08 / 2026-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

RQ2 sử dụng kết quả xếp hạng/bằng chứng của RQ1. Không mở rộng RQ2 thành một khóa luận độc lập.

### Lý do

Giữ phạm vi phù hợp với khóa luận đại học.

### Ảnh hưởng

- **Dữ liệu:** sử dụng lại câu hỏi và tập bằng chứng của RQ1.
- **Cấu trúc dữ liệu:** RQ2 có thể bổ sung nhãn về mức độ đầy đủ.
- **Thực nghiệm:** RQ2 thực hiện sau khi RQ1 đã chốt.
- **Trình bày:** RQ2 đánh giá hệ quả của kết quả RQ1.

---

## D012 — RQ3 là phần tùy chọn

**Ngày:** 2026-08
**Trạng thái:** OPTIONAL
**Thay thế:** không có

### Quyết định

RQ3 chỉ thực hiện nếu còn đủ thời gian sau RQ1 và RQ2.

### Lý do

Bảo vệ phạm vi cốt lõi của khóa luận.

### Ảnh hưởng

- **Dữ liệu và cấu trúc dữ liệu:** chưa có yêu cầu bổ sung.
- **Thực nghiệm:** hiện không có phần việc phụ thuộc RQ3.
- **Trình bày:** RQ3 không phải yêu cầu bắt buộc.

---

## D014 — Chất lượng nguồn tài liệu nghiên cứu

**Ngày:** 2026-08
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Ưu tiên công trình được phản biện, nghiên cứu nền tảng và công trình đã được cộng đồng công nhận. Không tuyên bố “chưa ai làm” nếu chưa có bằng chứng mạnh.

### Lý do

Bảo đảm khoảng trống nghiên cứu có căn cứ.

### Ảnh hưởng

- **Dữ liệu, cấu trúc dữ liệu và thực nghiệm:** không thay đổi.
- **Trình bày:** bảo đảm chất lượng tổng quan tài liệu và lập luận về khoảng trống nghiên cứu.

---

## D015 — Quy trình quản lý bối cảnh dự án

**Ngày:** 2026-09-09
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Bối cảnh dự án được quản lý qua:

```text
MASTER_CONTEXT.md
CURRENT_STATE.md
DECISION_LOG.md
```

Thứ tự ưu tiên: chỉ dẫn/tệp mới nhất → CURRENT_STATE → quyết định ACTIVE mới nhất → MASTER_CONTEXT → các trao đổi cũ.

### Lý do

Tránh mất hoặc hiểu sai bối cảnh.

### Ảnh hưởng

- **Dữ liệu, cấu trúc dữ liệu và trình bày:** không thay đổi.
- **Thực nghiệm:** có thể truy vết các quyết định theo phiên bản.

---

## D016 — Tập 30 ứng viên BM25 dùng cho so sánh có kiểm soát

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** T001

### Quyết định

Bộ kiểm thử RQ1 hiện tại dùng BM25 để lấy 30 ứng viên đầu cho mỗi câu hỏi, sau đó chốt cố định tập ứng viên.

Truy xuất bằng biểu diễn đặc hoặc kết hợp nhiều phương pháp không phải bước truy xuất ban đầu đang áp dụng trong RQ1.

### Lý do

Chương trình/cấu hình và bộ kiểm thử hiện dùng `TOP_N=30`. So sánh Hard/Soft cần một tập ứng viên ban đầu dùng chung.

### Ảnh hưởng

- **Dữ liệu:** 30 ứng viên/câu hỏi.
- **Cấu trúc dữ liệu:** không đổi cấu trúc tập ứng viên.
- **Thực nghiệm:** RQ1a/RQ1b dùng chung 30 ứng viên BM25.
- **Trình bày:** mô tả phương pháp cơ sở là BM25, không phải truy xuất ngữ nghĩa/kết hợp.

---

## D017 — Nguồn gốc thuộc về đoạn; mức liên quan phụ thuộc câu hỏi

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Thông tin nguồn gốc chuẩn thuộc về bản thân đoạn:

```text
chunk_id → provenance
```

Mức liên quan được gán theo từng cặp câu hỏi–đoạn:

```text
(query_id, chunk_id) → relevance
```

`appears_in_queries` chỉ là siêu dữ liệu truy vết. Tập ứng viên đã chốt là căn cứ chính thức cho quan hệ câu hỏi–ứng viên.

### Lý do

Nguồn gốc mô tả bản chất của đoạn. Mức liên quan mô tả đoạn có trả lời một câu hỏi cụ thể hay không. Gán nguồn gốc của đoạn theo yêu cầu câu hỏi sẽ gây rò rỉ thông tin.

### Ảnh hưởng

- **Dữ liệu:** chỉ sử dụng lại nguồn gốc khi định danh và nội dung đoạn không đổi.
- **Cấu trúc dữ liệu:** tách nguồn gốc và mức liên quan.
- **Thực nghiệm:** đối chiếu yêu cầu của câu hỏi với nguồn gốc vốn có của đoạn.
- **Trình bày:** phân biệt tương thích nguồn gốc với liên quan nội dung.

---

## D018 — Quy tắc yêu cầu thời gian của bằng chứng

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Chỉ đưa `evidence_periods` vào `required_fields` khi thời gian là một phần của thông tin mà câu hỏi yêu cầu.

Nếu thời gian chỉ xác định báo cáo nguồn cho một câu hỏi chính sách không gắn với kỳ cụ thể:

```text
reporting_period = bắt buộc
evidence_periods = []
evidence_periods không bắt buộc
```

Không áp dụng quy tắc máy móc:

```text
NOTES → evidence_periods=[]
```

POINT_IN_TIME và RANGE là hai loại thời gian khác nhau.

### Lý do

Kỳ báo cáo và kỳ của thông tin/bằng chứng có ý nghĩa khác nhau. Q070/Q084 cho thấy sự khác biệt này.

### Ảnh hưởng

- **Dữ liệu:** Q070/Q084 sử dụng `evidence_periods` rỗng.
- **Cấu trúc dữ liệu:** giữ cả kỳ báo cáo và kỳ bằng chứng.
- **Thực nghiệm:** Hard/Soft dùng các trường bắt buộc có căn cứ ngữ nghĩa.
- **Trình bày:** phân biệt rõ thời gian báo cáo với thời gian bằng chứng.

---

## D019 — RQ1b sử dụng nguồn gốc trích xuất chưa sửa bằng dữ liệu chuẩn

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

RQ1b giữ nguyên câu hỏi, thông tin nguồn gốc chuẩn của câu hỏi, `required_fields`, tập ứng viên đã chốt, điểm/thứ hạng BM25, nhãn liên quan chuẩn, bằng chứng chuẩn, bộ đối chiếu, hệ số lambda của Soft và trọng số các trường.

Chỉ thay thông tin nguồn gốc của đoạn ứng viên từ Gold sang Extracted. Không sửa nguồn gốc máy trích xuất bằng dữ liệu chuẩn trước khi chạy RQ1b.

### Lý do

RQ1b đo suy giảm do lỗi trích xuất nguồn gốc. Thay tập ứng viên hoặc dùng dữ liệu chuẩn sửa nguồn gốc trích xuất sẽ làm lẫn các yếu tố trong thực nghiệm.

### Ảnh hưởng

- **Dữ liệu:** giữ nguyên nguồn gốc máy như khi tạo.
- **Cấu trúc dữ liệu:** tách bản chuẩn và bản trích xuất.
- **Thực nghiệm:** Hard Extracted/Soft Extracted dùng cùng 30 ứng viên đã chốt.
- **Trình bày:** đánh giá độ vững khi thông tin nguồn gốc không hoàn hảo.

---

## D020 — Trình bày đóng góp không dựa trên tuyên bố về độ tin cậy

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** D013

### Quyết định

Không trình bày đóng góp hiện tại là thuật toán xếp hạng Hard–Soft mới hoặc bộ xếp hạng lại có xét độ tin cậy của nguồn gốc khi chương trình Soft chưa sử dụng độ tin cậy này.

Cách trình bày đóng góp hiện tại:

1. Biểu diễn thông tin nguồn gốc tài chính theo quy tắc có thể áp dụng.
2. Đánh giá có kiểm soát việc xếp hạng sử dụng thông tin nguồn gốc.
3. Phân tích lỗi và độ vững khi chuyển từ nguồn gốc chuẩn sang trích xuất.
4. Hiệu chỉnh temporal provenance có chọn lọc dựa trên PDF nguồn với quyền từ chối và kiểm tra an toàn.
5. Đánh giá mức độ đầy đủ của tập bằng chứng.
6. Phương pháp xây dựng bộ kiểm thử có thể tái lập.

### Lý do

Soft hiện dùng điểm đối chiếu trường xác định và hệ số lambda cố định. Giá trị nghiên cứu mạnh nhất nằm ở phương pháp và kết quả thực nghiệm, không phải tính mới của thuật toán.

### Ảnh hưởng

- **Dữ liệu:** RQ1 hiện không yêu cầu trường độ tin cậy.
- **Cấu trúc dữ liệu:** không thay đổi.
- **Thực nghiệm:** không tuyên bố sử dụng độ tin cậy nếu chưa có thực nghiệm tương ứng.
- **Trình bày:** tránh nói quá tính mới.

---

## D021 — Quy tắc khi nào cần truy xuất lại

**Ngày:** 2026-09-14
**Trạng thái:** ACTIVE
**Thay thế:** không có

### Quyết định

Chỉ sửa thông tin nguồn gốc chuẩn của câu hỏi, `required_fields` hoặc siêu dữ liệu gán nhãn không đòi hỏi chạy lại BM25 nếu văn bản câu hỏi, kho văn bản và bộ truy xuất không đổi.

Thay văn bản câu hỏi, nội dung có thể tìm kiếm trong kho, bộ tách từ hoặc cấu hình truy xuất thì phải có phiên bản truy xuất/tập ứng viên tương thích.

### Lý do

Xếp hạng BM25 phụ thuộc đầu vào văn bản truy xuất, không phụ thuộc nguồn gốc chuẩn của câu hỏi.

### Ảnh hưởng

- **Dữ liệu:** sửa siêu dữ liệu có thể giữ nguyên thứ hạng ứng viên.
- **Cấu trúc dữ liệu:** siêu dữ liệu câu hỏi chính thức phải được đồng bộ.
- **Thực nghiệm:** không truy xuất lại chỉ vì sửa nhãn.
- **Trình bày:** phiên bản tập ứng viên phải khớp đầu vào truy xuất thực tế.

---

## D022 — Bộ kiểm thử v2 đang áp dụng và đầu ra thực nghiệm tách biệt

**Ngày:** 2026-09-15
**Trạng thái:** ACTIVE
**Thay thế:** không có; lựa chọn phiên bản vận hành theo D004, D017, D018 và D021.

Cập nhật đường dẫn ngày 2026-10-09: các đường dẫn trong quyết định gốc bên dưới ghi lại bố trí tại thời điểm quyết định. Tập ứng viên/tệp khóa đang dùng đã chuyển sang `data/output/rq1/shared/v2/`; kết quả chuẩn sang `data/output/rq1/rq1a/v2/`; kết quả trích xuất và phân tích so sánh sang `rq1b/v2/`. Khi đó RQ2 vẫn ở ngoài RQ1, tại `data/output/rq2/`. Việc chuyển chỉ thay nơi lưu, không đổi nội dung hay thiết kế thực nghiệm; xem `data/output/relocation_manifest_20261009.json`. D024 ghi việc tổ chức dữ liệu chuẩn và chuyển lưu trữ RQ2 ngày 2026-10-11; quyết định về bộ kiểm thử/cách tính điểm trong D022 không đổi.

### Quyết định

Dùng `data/output/query_candidates_v2.jsonl` và tệp khóa v2 riêng cho RQ1 đang áp dụng. Giữ tập/tệp khóa v1 và các kết quả lịch sử. Chỉ truy xuất lại Q070/Q084 đã đổi văn bản khi kiểm tra tính tương thích của kho văn bản và bộ truy xuất đạt yêu cầu; sử dụng lại danh sách ứng viên của 85 câu hỏi khác, không tính lại điểm. Rà soát toàn bộ 60 cặp câu hỏi–ứng viên phiên bản mới, kể cả ứng viên được giữ. Chỉ sử dụng lại nguồn gốc chuẩn của ứng viên sau khi kiểm tra định danh nguồn/nội dung.

Việc người dùng sửa `query_provenance.evidence_periods` nhúng thành `[]` cho Q070/Q084 là sửa siêu dữ liệu câu hỏi sau truy xuất. Cập nhật mã băm tập v2 trong tệp khóa, không thay tập ứng viên, thứ hạng, điểm hoặc nguồn gốc máy của đoạn ứng viên. Không gọi siêu dữ liệu câu hỏi đã sửa là đầu ra bộ trích xuất chưa chỉnh sửa: bộ trích xuất câu hỏi hiện vẫn trả RANGE. Hard/Soft tiếp tục đọc `gold_query_provenance` và `required_fields` từ `data/queries/queries.jsonl`, không đọc siêu dữ liệu câu hỏi nhúng trong tập ứng viên.

Theo bố trí gốc, lưu kết quả đang áp dụng dưới `data/output/v2/`; chỉ chạy trên tập đã chốt, tắt các bước chuẩn bị nhãn/xây dựng bằng chứng chuẩn trong khi xếp hạng. Khi chuyển sang chế độ trích xuất, tuân thủ D019 trên cùng đầu vào bộ kiểm thử.

### Lý do

Đổi văn bản câu hỏi làm kết quả truy xuất cũ của câu hỏi đó không còn phù hợp. Tách phiên bản giúp tái lập và ngăn trình bày kết quả v1 cũ như v2. Sửa siêu dữ liệu câu hỏi không cho phép dùng dữ liệu chuẩn sửa nguồn gốc trích xuất của ứng viên.

### Ảnh hưởng

- **Dữ liệu:** v2 đang áp dụng; v1 và các bản sao nhãn là dữ liệu lịch sử.
- **Cấu trúc dữ liệu:** không đổi cấu trúc chuẩn hay bộ đối chiếu; các trường bắt buộc theo câu hỏi vẫn được khai báo rõ.
- **Thực nghiệm:** chạy chế độ chuẩn với mã băm v2 đã chốt và đường dẫn riêng; không chạy lại BM25 trong Hard/Soft.
- **Trình bày:** xác định phiên bản bộ kiểm thử, phân biệt v2 với v1; không suy ra ý nghĩa thống kê hoặc độ vững RQ1b chỉ từ kết quả chuẩn.

---

## D023 — Chốt yêu cầu bằng chứng và danh sách loại trừ RQ2 đã được con người duyệt

**Ngày:** 2026-10-11
**Trạng thái:** ACTIVE
**Thay thế:** chỉ phần biểu diễn/gán nhãn yêu cầu trong T003; quy tắc hỗ trợ bằng chứng/đánh giá vẫn chưa chốt.

### Quyết định

Dữ liệu chuẩn chính thức cho quan hệ câu hỏi–đơn vị bằng chứng bắt buộc đã được chốt ở bản v1 trong `data/gold/rq2/query_requirements.jsonl`, cùng `rq2_exclusions.jsonl` và `manifest.json`. Người duyệt đã xác nhận rõ cả 64 bản nháp còn lại sau vòng kiểm tra câu hỏi khó và xử lý trường hợp cần phân xử; không suy ra phê duyệt từ nhãn READY hoặc việc AI tạo bản nháp.

Quy mô: 87 câu hỏi RQ1 không đổi = 81 câu hỏi RQ2 đủ điều kiện đã duyệt + 6 câu hỏi loại trừ do ngữ nghĩa mơ hồ (Q031, Q050, Q051, Q058, Q062, Q085). Tệp đủ điều kiện có 155 đơn vị, gồm 117 NUMERIC_FACT và 38 NARRATIVE_ASSERTION, tính trực tiếp từ tệp hợp nhất. Câu hỏi đủ điều kiện có yêu cầu không rỗng; câu hỏi loại trừ có yêu cầu null, không dùng danh sách rỗng. Việc loại khỏi RQ2 không xóa/sửa câu hỏi RQ1 hoặc thay nhãn liên quan, nguồn gốc hay tập ứng viên RQ1.

Giữ sáu quy tắc gán nhãn đã được duyệt:

1. Với câu hỏi yêu cầu danh sách đóng, mỗi điều kiện nội dung trong danh sách là một đơn vị.
2. Với chính sách dạng văn bản, tách theo khía cạnh chính sách thực chất, không theo câu/mệnh đề.
3. Nguyên tắc chung và quy tắc cụ thể có thể là hai đơn vị khi quy tắc cụ thể bổ sung thông tin cần thiết không suy ra đầy đủ từ nguyên tắc chung.
4. Câu hỏi tính toán cần các toán hạng; kết quả suy ra không phải đơn vị bằng chứng bổ sung.
5. Khi không thể khôi phục duy nhất vai trò tài chính mà câu hỏi muốn hỏi, con người có thể quyết định loại khỏi RQ2; không tự đoán vai trò hoặc tự cộng thành tổng.
6. Cách trình bày chênh lệch có dấu hay trị tuyệt đối không làm thay đổi dữ liệu chuẩn nếu toán hạng vẫn giống nhau.

Giữ nội dung và căn cứ nguồn đã duyệt của 16 câu hỏi khó cùng Q065. Q065 có hai toán hạng, phép toán RATIO và truy vết xác minh bố cục PDF. Chỉ thực hiện chỉnh sửa được cho phép: ghi chú Q017/Q030 và cách diễn đạt báo cáo riêng của Q073. Cảnh báo số liệu OCR của Q017/Q030 vẫn giữ; duyệt yêu cầu không có nghĩa số liệu đã được chứng nhận chính xác.

Không thay yêu cầu hay danh sách loại trừ dựa trên kết quả RQ2. Lỗi gán nhãn thực tế phát hiện sau này phải được sửa bằng phiên bản mới có ghi nhận rõ; không âm thầm sửa bản chuẩn đã chốt. Không dùng kết quả xếp hạng/phương pháp để xác định yêu cầu.

### Giới hạn phạm vi

`query_requirements_final=true`, `support_mapping_final=false`, `evaluation_ready=false`. Chưa tạo `unit_support.jsonl`, nhãn ứng viên–đơn vị, kết quả mức đầy đủ của tập ứng viên hay chỉ số RQ2. Quy tắc gán nhãn bằng chứng hỗ trợ, cách tính độ bao phủ/mức đầy đủ và K vẫn cần quy định rồi chốt. Quyết định này không tuyên bố thực nghiệm RQ2 hoàn tất và không thay phạm vi sử dụng kết quả RQ1 trong D011.

### Căn cứ và ảnh hưởng

- **Dữ liệu:** 81 mã đủ điều kiện và 6 mã loại trừ là hai tập không giao nhau, bao phủ đủ 87 câu hỏi.
- **Cấu trúc dữ liệu:** các trường query_id/query_text/query_type/answer_operation/required_evidence_units, cùng thông tin phê duyệt/nguồn nhất quán; exclusions được lưu riêng.
- **Thực nghiệm:** bộ đánh giá sau này phải đọc yêu cầu chuẩn chính thức, không đọc bản nháp cũ; gán nhãn hỗ trợ/đánh giá chưa bắt đầu.
- **Trình bày:** trạng thái FROZEN chỉ áp dụng cho yêu cầu/danh sách loại trừ. Bằng chứng hoàn tất được lưu tại `data/gold/rq2/audit_trail/requirement_merge/finalization_report.md` và `finalization_manifest.json`; trạng thái/mã băm phát hành chính thức nằm trong `data/gold/rq2/manifest.json`.

---

## D024 — Lưu dữ liệu chuẩn theo câu hỏi nghiên cứu và tách phần truy vết RQ2

**Ngày:** 2026-10-11
**Trạng thái:** ACTIVE
**Thay thế:** chỉ quy ước lưu lịch sử làm việc RQ2 trước đây theo yêu cầu rõ của người dùng; không đổi quyết định khoa học RQ1/RQ2.

**Cập nhật 2026-10-19:** phần bố trí/lưu giữ `audit_trail/` bên dưới là lịch sử tại ngày 2026-10-11, đã được thay bằng quy trình giản lược theo D025. Quy ước Gold RQ1 và phân biệt tệp yêu cầu chính thức với tệp hỗ trợ đang làm việc vẫn áp dụng.

### Quyết định

Dữ liệu chuẩn RQ1 nằm trong `data/gold/rq1/`: `candidate_annotations.jsonl`, `candidate_provenance.jsonl`, `gold_evidence.jsonl` và bản sao lịch sử `candidate_provenance.before_statement_taxonomy_migration.jsonl`. Bản sao này không phải dữ liệu chuẩn đang dùng. Bốn tệp được chuyển nguyên byte và các chương trình Python đọc chúng đã cập nhật đường dẫn; tham số, nhãn và kết quả không đổi.

Các tệp chính thức RQ2 ở cấp ngoài của `data/gold/rq2/`: `query_requirements.jsonl`, `rq2_exclusions.jsonl`, `manifest.json`, `README.md`. `unit_support.jsonl` dành cho giai đoạn hỗ trợ bằng chứng được duyệt sau này và hiện chưa có.

Toàn bộ 34 tệp kết quả/truy vết RQ2 trước đó được chuyển nguyên vẹn vào `data/gold/rq2/audit_trail/`, giữ các phiên bản và cấu trúc thư mục. `data/output/rq2/` được giữ và hiện trống. **Phần truy vết không phải dữ liệu chuẩn chính thức.** Không đọc đệ quy các bản nháp, danh sách loại trừ/trạng thái duyệt cũ và báo cáo ở đây làm dữ liệu chuẩn cho thực nghiệm. Chỉ dùng đường dẫn tệp chính thức; danh mục hiện tại là `audit_trail/current_artifact_index.json`.

Không sửa báo cáo/tệp kê khai đã chốt để thay đường dẫn hay mã băm chương trình lịch sử. Tra đường dẫn cũ bằng:

- `data/gold/rq2/audit_trail/relocation_manifest.json`: các đường dẫn kết quả RQ2 trước đây.
- `data/output/gold_relocation_manifest_20261011.json`: các đường dẫn RQ1 từng ở cấp ngoài data/gold và thay đổi đường dẫn trong Python.

Giữ nguyên bản sao cấu hình và bản chụp các đợt chuyển dữ liệu. Đường dẫn làm việc RQ2 trong bộ tạo dữ liệu cũ là ghi nhận lịch sử; chuyển nơi lưu không cho phép chạy lại hay tái tạo. Tên tệp/thư mục mới mô tả vai trò, không dùng tên viết tắt của các bước trao đổi.

### Lý do và ảnh hưởng

- **Dữ liệu:** tổ chức theo câu hỏi nghiên cứu, giữ nguyên byte dữ liệu chuẩn và đầy đủ lịch sử; chuyển nơi lưu không thay câu hỏi, đơn vị bằng chứng, chỉ số hay quy mô.
- **Cấu trúc dữ liệu:** phân biệt rõ nơi lưu lịch sử với dữ liệu chính thức, dù cùng dưới `data/gold/`.
- **Chương trình:** cập nhật đường dẫn trong cấu hình, phân tích/xuất bằng chứng RQ1b và hai chương trình gán nhãn; kiểm tra cú pháp/đường dẫn/mã băm đạt yêu cầu; không chạy lại truy xuất/xếp hạng/đánh giá.
- **Trình bày:** giữ nguồn gốc tại thời điểm tạo, tra đường dẫn qua tệp kê khai và không đánh đồng dọn thư mục với hoàn thành thực nghiệm hay kiểm chứng phát hành Git.

---

## D025 — Gán nhãn hỗ trợ RQ2 bằng bộ tệp nội dung giản lược

**Ngày ghi nhận:** 2026-10-19
**Trạng thái:** ACTIVE
**Thay thế:** phần lưu truy vết và thao tác duyệt riêng của quy trình RQ2 cũ; không thay D011, yêu cầu/loại trừ D023 hoặc bố trí Gold RQ1 của D024.

### Quyết định đã được người dùng lựa chọn

Giữ quy tắc gán nhãn ở `data/gold/rq2/rules/` và nội dung đang gán nhãn ở `data/gold/rq2/support_annotation/`. Không yêu cầu khôi phục `audit_trail/`, nhật ký, người/ngày duyệt hay hệ thống trạng thái riêng đã bỏ. `data/output/rq2/` tiếp tục để trống trong giai đoạn gán nhãn. Vị trí dưới Gold không tự biến bản làm việc thành Gold hỗ trợ cuối.

1. Dùng `blinded_worklist.jsonl` để đọc nguồn; nhập nhãn cặp ở `pair_support_review.jsonl` với tám trường query_id, unit_id, display_id, chunk_id, proposed_label, support_type, support_reason, review_note.
2. Giữ nhóm gợi ý ở `support_sets`; nhập lựa chọn nhóm của người gán nhãn ở `human_support_sets` và căn cứ tại `review_note` của đơn vị trong `unit_support_draft.jsonl`. Các nhóm là HOẶC, các đoạn trong nhóm là VÀ; `null` là chưa kết luận, `[]` là lựa chọn không có nhóm đủ, không phải bỏ qua đơn vị.
3. Không dùng `human_decision` trong `needs_review.jsonl` hoặc `inference_audit.json`. Giữ nghi vấn thực sự cần kiểm tra, phép tính, toán hạng và điều kiện áp dụng; chỉ bỏ nghi vấn sau khi kết luận liên quan đã rõ ở unit. Không tự đóng nghi vấn do điền trường, tính ra số khớp hoặc xác minh riêng lỗi OCR.
4. Dùng hướng dẫn tại `rules/annotation_guideline.md` và bảy quy tắc trong `rules/inference_rules.json`; các bản trong thư mục gán nhãn phục vụ đối chiếu đồng bộ. Ba quy tắc suy ra đơn vị là INVENTORY_NET_FROM_GROSS_AND_ALLOWANCE 1.0, SUM_COMPONENTS_TO_UNIT_TOTAL 1.1 và BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES 1.0; không tự chấp nhận nhóm chỉ vì quy tắc đã có. Mỗi application phải thỏa điều kiện và được duyệt riêng.
5. Không thay query requirements, ứng viên cố định, dữ liệu OCR, tham số hoặc kết quả RQ1 trong quá trình gán nhãn. PDF dùng xác minh nguồn, không đưa toán hạng ngoài tập ứng viên vào bằng chứng để tính độ đầy đủ. Chốt Gold hỗ trợ và đánh giá RQ2 phải là bước riêng, không tự thực hiện khi cập nhật tài liệu.

### Tiến độ kiểm tra tại thời điểm ghi nhận

4.470/4.650 cặp đã có nhãn, thuộc 78 query đã điền đủ cặp; Q067–Q069 còn 180 cặp trống. Có sáu nhãn NEEDS_REVIEW. `human_support_sets` đã được điền ở 147/155 đơn vị: 79 có nhóm, 68 là danh sách rỗng; tám đơn vị còn null. Đây là tiến độ nhập nội dung, không phải xác nhận ngữ nghĩa hoặc phê duyệt cuối. Chi tiết ở CURRENT_STATE mục 42.

**Cập nhật trạng thái 2026-10-25:** kiểm tra trực tiếp hiện có 4.650/4.650 cặp mang nhãn, 81/81 query đã điền đủ; phân bố FULL/PARTIAL/NONE/NEEDS_REVIEW là 80/141/4.422/7. `human_support_sets` vẫn được điền ở 147/155 đơn vị, còn tám `null`. Đây vẫn là tiến độ nhập annotation, không phải thay đổi quyết định D025 hay chốt Gold hỗ trợ; trạng thái đầy đủ nằm ở CURRENT_STATE mục 42.

**Cập nhật trạng thái 2026-10-28:** `data/output/rq2/metrics_foundation/` có implementation/test/đặc tả nền tảng membership-only, không phải output benchmark chính thức. Lớp source eligibility cũ có tham chiếu kết quả phương pháp đã được rollback; D030 được bổ sung protocol method-isolated.

Khi ghi nhận ban đầu, bộ kiểm tra dừng ở lỗi worklist khác nguồn đối chiếu: 180 bản ghi Q067–Q069 mang cấu trúc phiếu nhãn thay vì nội dung worklist. Cập nhật tiếp cùng ngày theo yêu cầu người dùng: đã khôi phục riêng 180 bản ghi này từ nguồn dựng còn giữ, giữ nguyên định danh/thứ tự, toàn bộ nhãn và lựa chọn nhóm. Kiểm tra cấu trúc hiện PASS, 15 bài kiểm thử PASS; 173 tệp dữ liệu khác và phần worklist ngoài ba query giữ nguyên byte. Đây là sửa cấu trúc, không phải phê duyệt annotation hoặc thay đổi quyết định nghiên cứu. Danh sách 122 mục needs_review chưa được đối chiếu lại đầy đủ với nhãn mới; không suy ra các mục cũ vẫn mở/đã đóng và không tự sửa nhãn để làm kiểm tra đạt.

### Giới hạn và ảnh hưởng

- Yêu cầu vẫn chốt ở 81 query, 155 đơn vị, sáu loại trừ. Chưa có `unit_support.jsonl`; `support_mapping_final=false`, `evaluation_ready=false` vẫn đúng.
- Chưa chốt K/chỉ số vận hành và chưa chạy thí nghiệm RQ2. Số nhãn FULL, nhóm được chọn hoặc danh sách rỗng không phải kết quả Coverage/Sufficiency.
- Quyết định ghi nhận cách thao tác đã thống nhất, không tạo thêm cơ chế phê duyệt/truy vết, không tự duyệt dữ liệu nháp và không chạy lại retrieval/ranking/evaluation.

---

## D026 — Tên đề tài hiện tại

**Ngày:** 2026-10-25
**Trạng thái:** ACTIVE
**Thay thế:** cách diễn đạt tên đề tài trong D001; phạm vi nghiên cứu cốt lõi của D001 vẫn áp dụng.

### Quyết định

Tên tiếng Việt hiện tại là **“Nghiên cứu nâng cao độ tin cậy và độ đầy đủ của bằng chứng trong hỏi–đáp báo cáo tài chính PDF tiếng Việt”**.

Tên tiếng Anh hiện tại là **“A Study on Improving Evidence Reliability and Sufficiency in Vietnamese Financial Report PDF Question Answering”**.

Hệ thống nhiều tác tử/LangGraph, nếu được dùng trong sản phẩm, vẫn là implementation/orchestration chứ không phải đóng góp nghiên cứu chính.

### Lý do

Tên mới bao quát hai trục đã được triển khai hoặc đang xây dựng: độ tin cậy của bằng chứng qua RQ1a–RQ1c và độ đầy đủ của tập bằng chứng qua RQ2. Cách diễn đạt không thu hẹp đóng góp vào riêng OCR hoặc một thành phần triển khai.

### Ảnh hưởng

- **Dữ liệu:** không thay đổi benchmark hoặc nhãn.
- **Cấu trúc dữ liệu:** không thay đổi schema.
- **Thực nghiệm:** RQ1 và RQ2 tiếp tục là hai trục đánh giá chính.
- **Trình bày:** dùng tên mới trong báo cáo, biểu mẫu và slide; không mô tả multi-agent là điểm mới chính.

---

## D027 — RQ1 gồm RQ1a, RQ1b và RQ1c

**Ngày:** 2026-10-25
**Trạng thái:** ACTIVE
**Thay thế:** D002.

### Quyết định

RQ1 gồm ba phần trên cùng frozen BM25 Top-30 benchmark:

- RQ1a: đo tác động của Gold Candidate Provenance lên Hard/Soft ranking.
- RQ1b: đo suy giảm khi dùng Extracted Candidate Provenance và phân tích lỗi.
- RQ1c: đối chiếu temporal provenance với PDF nguồn bằng SG-STR, đánh giá correction safety và tác động downstream lên Hard/Soft ranking.

RQ1c không thay đổi candidate pool, Gold relevance, matcher hoặc công thức Hard/Soft; chỉ thay candidate provenance bằng source-derived result đã qua decision policy.

### Lý do

RQ1b xác định temporal provenance là nguyên nhân chính làm mất Gold evidence trong Hard filtering. RQ1c kiểm tra một phương pháp khắc phục có căn cứ nguồn thay vì chỉ mô tả suy giảm.

### Ảnh hưởng

- **Dữ liệu:** dùng lại 841 unique candidates và 2.610 pairs đã chốt; lưu RQ1c artifact riêng.
- **Cấu trúc dữ liệu:** giữ năm trường provenance; bổ sung inference trace và decision metadata riêng, không sửa Gold schema.
- **Thực nghiệm:** câu chuyện RQ1 đi từ oracle → extracted degradation → selective source-grounded reconciliation.
- **Trình bày:** D002 không còn áp dụng; báo cáo RQ1 phải trình bày đủ ba phần.

---

## D028 — SG-STR dùng hiệu chỉnh có chọn lọc và hai kiểm tra an toàn

**Ngày:** 2026-10-25
**Trạng thái:** ACTIVE
**Thay thế:** không có.

### Quyết định

SG-STR chỉ xử lý `table_row`; non-table nhận `SKIP`. Phương pháp định vị dòng nguồn, liên kết từng giá trị với cột số và đường tiêu đề, rồi suy canonical period từ PDF/OCR evidence. Chỉ phát hành `RECONCILE` khi source-derived mapping đầy đủ, duy nhất và vượt qua:

1. **Kiểm tra phạm vi tiêu đề cha:** parent chỉ chi phối các child columns được geometry/cấu trúc hỗ trợ; thiếu bao phủ đầy đủ phải `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)`.
2. **Kiểm tra xung đột kỳ thời gian:** parent thiếu bằng chứng không được ghi đè child period có semantics rõ; xung đột không phân giải được phải `ABSTAIN`.

Bốn quyết định đầu ra là `SKIP`, `KEEP_VERIFIED`, `RECONCILE`, `ABSTAIN`. `SKIP`/`ABSTAIN` giữ Extracted periods. Inference không dùng query text, query periods, Gold provenance hoặc Gold relevance để suy period; Gold chỉ dùng sau inference để đánh giá.

Hai baseline OCR/quy tắc thời gian và tái dựng cấu trúc bảng dùng chung khâu định vị nguồn đã làm sạch. Vì vậy đây là conditional comparison, không phải so sánh các pipeline localization độc lập.

### Lý do

Phiên bản SG-STR chưa có hai kiểm tra an toàn sửa đúng 37 mismatches nhưng sửa sai bốn candidates vốn đúng do parent header bị phát hiện không đầy đủ và mở rộng quá phạm vi. Hai kiểm tra chuyển bốn ca này sang `ABSTAIN` mà không làm mất 37 ca sửa đúng trên benchmark hiện tại.

### Ảnh hưởng

- **Dữ liệu:** không sửa PDF, frozen pool/lock, Gold labels hoặc kết quả RQ1 cũ; artifact nằm riêng dưới `data/gold/rq1/rq1c_audit/` và `data/output/rq1/rq1c/`.
- **Cấu trúc dữ liệu:** lưu value-level mapping, source bbox, column/header evidence, decision và reason code để truy vết.
- **Thực nghiệm:** đánh giá correction, false correction, abstention, pair impact, Gold-pair survival và Hard/Soft ranking; không dùng MRR thay thế safety audit.
- **Trình bày:** kết quả hiện tại chỉ là quan sát trên frozen benchmark; chưa tuyên bố khái quát vì chưa có holdout độc lập và Gold chưa có alignment cấp giá trị.

---

## D029 — Người dùng kiểm soát commit và push

**Ngày:** 2026-10-25
**Trạng thái:** ACTIVE
**Thay thế:** không có.

### Quyết định

Người dùng tự thực hiện mọi thao tác Git `commit` và `push`. Trợ lý không commit hoặc push; nếu có yêu cầu nhắc tới commit, trợ lý chỉ chuẩn bị/kiểm tra thay đổi và ghi chú để người dùng thực hiện thủ công.

Các file Word có thể được lưu trữ ngoài repository theo lựa chọn của người dùng. Office lock files `~$*.docx` được bỏ qua; không tự khôi phục các tài liệu đã được người dùng chủ động di chuyển.

### Lý do

Người dùng muốn trực tiếp kiểm soát lịch sử Git và việc công bố repository, đồng thời tách tài liệu Word dùng để lưu trữ khỏi mã/dữ liệu nghiên cứu.

### Ảnh hưởng

- **Dữ liệu:** không thay đổi nội dung benchmark.
- **Cấu trúc dữ liệu:** không thay đổi schema; trạng thái file Word trong Git cần được người dùng xác nhận khi commit.
- **Thực nghiệm:** không ảnh hưởng kết quả; manifest/hash vẫn phải được kiểm tra trước khi bàn giao.
- **Trình bày:** báo cáo trạng thái phải nói rõ “chưa commit/push” khi working tree còn thay đổi.

---

## D030 — Tách xác minh PDF khỏi độ đầy đủ của candidate trong RQ2

**Ngày:** 2026-10-27
**Trạng thái:** ACTIVE
**Thay thế:** làm rõ D025, không thay yêu cầu/loại trừ D023 hoặc Gold RQ1.

### Quyết định

RQ2 phân biệt hai lớp: `SOURCE_VERIFIED` xác nhận sự thật tại PDF nguồn; `REPRESENTATION_FULL` xác nhận candidate cố định tự giữ đủ thông tin để hỗ trợ unit. PDF được dùng để kiểm tra OCR, bố cục và quan hệ cột nhưng không trở thành một evidence candidate ngầm. Candidate có đúng dòng/giá trị nhưng thiếu kỳ hoặc ngữ nghĩa thiết yếu vẫn là `PARTIAL` ở lớp frozen representation.

Gold support không thay đổi theo phương pháp. Dùng hai ánh xạ method-independent: `representation_support_sets` cho nhóm tự đủ trong candidate gốc và `source_eligible_sets` cho nhóm được PDF xác nhận sẽ đủ nếu các điều kiện provenance/alignment ghi kèm được khôi phục đúng. Khi một phương pháp khôi phục đúng provenance bị thiếu, hiệu quả được đánh giá bằng lớp usable/representation-aware trên source-eligible set: chunk phải vừa nằm trong ranking vừa có output hiệu lực thỏa yêu cầu kỳ/alignment của unit. Coverage chỉ dựa trên representation chunk membership được giữ làm chẩn đoán, không đủ để kết luận tác động provenance.

### Lý do

Nếu dùng PDF để bù trực tiếp một tiêu đề cha không còn trong candidate, benchmark sẽ chấm một biểu diễn thiếu như bằng chứng đầy đủ và không còn đo đúng dữ liệu mà hệ thống thực sự nhận. Ngược lại, bỏ hẳn xác minh PDF sẽ mất ground truth cần thiết để đánh giá các phương pháp khôi phục provenance. Hai lớp giữ được cả source truth và tính công bằng của đánh giá.

### Ảnh hưởng

- **Annotation:** cặp đúng giá trị nhưng thiếu kỳ bắt buộc giữ `PARTIAL`; các nhãn/nhóm hiện có trái quy tắc phải được adjudicate trước khi freeze.
- **Chỉ số:** membership coverage chỉ được đánh giá từ support Gold đã freeze. Mọi metric cần source eligibility tiếp tục bị chặn cho đến khi blind draft được kiểm tra độc lập lần hai và freeze.
- **Dữ liệu:** không sửa PDF, candidate pool, requirements hoặc output phương pháp; không lấy Gold/query period làm input inference.
- **Trạng thái biểu diễn:** giữ quyết định hạ Q002/U1/C28 xuống PARTIAL và `human_support_sets=[]` của Q002/U1, Q011/U1. Không thay đổi pair Gold hoặc unit support khi rollback.

### Bổ sung chống rò rỉ — 2026-10-28

Source eligibility không được chọn từ intersection với lỗi, correction hoặc success/failure của một phương pháp. Quy trình mới phải lấy toàn bộ cặp `PARTIAL`, giữ cả ca âm lẫn ca dương trong audit, và chỉ đọc candidate, query-unit requirement cùng PDF nguồn. Sau các adjudication Q017, Q026 và Q077, worklist hiện có 146 cặp: 127 ca âm và 19 ca dương. Q017/U1/C21 và Q026/U1–U2/C27 là ca âm ở lớp temporal source eligibility vì cần suy luận ngoài temporal mapping; Q077/U1/C23 là ca dương vì PDF xác nhận duy nhất cột thứ nhất là Q2/2025. Draft hiện được lưu tại `data/gold/rq2/source_eligibility/`; việc đặt trong cây Gold không đồng nghĩa đã freeze. `official_gold_ready=false` vì cần người kiểm tra độc lập lần hai. Không mở output phương pháp và không chạy metric trước khi freeze.

---

# Các quyết định chưa chốt

## T002 — Giá trị K trong đánh giá

**Trạng thái:** TENTATIVE

Các giá trị từng được thảo luận:

```text
5
10
20
```

Các chỉ số hiện được triển khai/trình bày:

```text
MRR
nDCG@5
Hit@1
Hit@5
Recall@5
```

Việc mở rộng sang các giá trị K khác chưa được chốt.

---

## T003 — Các đơn vị bằng chứng bắt buộc cho RQ2

**Ngày:** 2026-09-14
**Trạng thái:** TENTATIVE

**Cập nhật 2026-10-11:** biểu diễn yêu cầu, yêu cầu/danh sách loại trừ được con người duyệt và bản chuẩn chính thức đã được áp dụng/chốt theo D023. Phần chưa chốt nay chỉ là quy tắc hỗ trợ đơn vị, độ bao phủ/mức đầy đủ ở cấp tập và K; không được hiểu rằng yêu cầu câu hỏi vẫn là bản nháp.

**Cập nhật 2026-10-19:** quy trình gán nhãn hỗ trợ và bộ quy tắc đang dùng được ghi nhận tại D025; annotation đã bắt đầu nhưng chưa chốt Gold hỗ trợ. T003 tiếp tục tạm thời ở phần đặc tả độ bao phủ/mức đầy đủ và K; không còn mô tả hỗ trợ đơn vị là chưa bắt đầu.

### Quyết định đang xem xét

Biểu diễn mỗi câu hỏi bằng `required_evidence_units`; xác định tập bằng chứng là đủ khi bao phủ toàn bộ đơn vị bắt buộc.

Các chỉ số dự kiến:

```text
Sufficiency@k
Evidence-unit Coverage@k
```

### Lý do

Từng đoạn có liên quan vẫn có thể không đủ cho câu hỏi cần nhiều bằng chứng.

### Ảnh hưởng nếu áp dụng

- **Dữ liệu:** cần gán nhãn mức đầy đủ/đơn vị bằng chứng chuẩn.
- **Cấu trúc dữ liệu:** cần cấu trúc riêng cho RQ2.
- **Thực nghiệm:** đánh giá k bằng chứng đầu của BM25/Hard/Soft.
- **Trình bày:** RQ2 đánh giá rõ ở cấp tập bằng chứng.

Yêu cầu câu hỏi đã chốt theo D023. Ánh xạ hỗ trợ đang được gán nhãn theo D025, chưa hoàn tất/chốt; quy tắc chỉ số/K chưa hoàn tất, chưa chạy thực nghiệm RQ2.

---

## T004 — Tập kiểm thử độc lập và tối ưu trọng số/threshold

**Ngày:** 2026-10-25
**Trạng thái:** TENTATIVE

### Quyết định đang xem xét

Xây dựng thêm tập PDF độc lập gồm doanh nghiệp, kỳ báo cáo và layout mới, có cả bảng xác định được và nguồn thật sự mơ hồ. Chia theo tài liệu thành development, validation và test; không chia ngẫu nhiên theo chunk.

Chỉ tối ưu trọng số định vị SG-STR, decision thresholds, Soft lambda và field weights trên development/validation. Khóa code, config và hashes trước khi mở test độc lập.

### Lý do

Tám PDF hiện tại đều đã tham gia khảo sát hoặc phát triển. Kết quả hiện có chưa đủ chứng minh generalization hoặc biện minh các trọng số/threshold trên nguồn mới.

### Ảnh hưởng nếu áp dụng

- **Dữ liệu:** cần PDF/query/Gold độc lập; quy mô và thành phần chính xác hiện `UNKNOWN`.
- **Cấu trúc dữ liệu:** có thể cần Gold alignment cấp `value_index → source bbox → column → header path → period`.
- **Thực nghiệm:** tách tuning khỏi test; báo cáo correction, false correction, abstention, ranking và RQ2 sufficiency mà không điều chỉnh sau khi mở test.
- **Trình bày:** chỉ đưa ra tuyên bố khái quát sau external validation; trước đó dùng nhãn `OBSERVED`/`UNKNOWN` phù hợp.

---

# Các quyết định không còn áp dụng

## D002 — Phân chia RQ1 trước khi có RQ1c

**Ngày:** 2026-08 / 2026-09
**Trạng thái:** DEPRECATED
**Được thay bởi:** D027.

### Quyết định cũ

RQ1 gồm hai phần:

- RQ1a: sử dụng thông tin nguồn gốc chuẩn của đoạn ứng viên.
- RQ1b: sử dụng thông tin nguồn gốc tự động trích xuất, có thể không chính xác; đánh giá độ vững trước lỗi.

### Lý do không còn áp dụng

Thiết kế hiện tại đã bổ sung RQ1c để đánh giá hiệu chỉnh temporal provenance có chọn lọc dựa trên PDF nguồn. Phân biệt Gold và Extracted provenance trong quyết định cũ vẫn được kế thừa trong D027.

---

## D013 — Cách trình bày đóng góp trước đây có xét độ tin cậy

**Ngày:** 2026-08 / 2026-09
**Trạng thái:** DEPRECATED
**Được thay bởi:** D020

### Quyết định cũ

Đóng góp trước đây được trình bày theo chuỗi: trích xuất nguồn gốc → chuẩn hóa → độ bất định/độ tin cậy → sử dụng nguồn gốc có xét độ tin cậy → độ vững trước lỗi → mức đầy đủ của bằng chứng.

### Lý do không còn áp dụng

Soft/RQ1b hiện không sử dụng độ tin cậy của nguồn gốc. Giữ cách diễn đạt đó sẽ nói quá phạm vi thực nghiệm đã triển khai.

---

## T001 — Tập ứng viên ban đầu khoảng 20 đoạn

**Trạng thái:** DEPRECATED
**Được thay bởi:** D016

### Quyết định cũ

Từng cân nhắc số ứng viên đầu khoảng 20 nhưng chưa chốt.

### Lý do không còn áp dụng

Bộ kiểm thử có kiểm soát hiện dùng:

```text
TOP_N = 30
```

---

# Mẫu ghi quyết định

```text
### DXXX — Tên ngắn của quyết định
Ngày: YYYY-MM-DD
Trạng thái: ACTIVE / TENTATIVE / OPTIONAL / DEPRECATED
Thay thế: [mã hoặc không có]

Quyết định:
...

Lý do:
...

Ảnh hưởng:
- dữ liệu:
- cấu trúc dữ liệu:
- thực nghiệm:
- trình bày:
```
## D-final-schema-cleanup — 2026-11-02

Quyết định cuối cùng trước giai đoạn benchmark độc lập là không lưu các điểm chẩn đoán parsing trong schema chunk/candidate sau khi dòng bảng đã được phát hành. Sáu trường `layout_confidence`, `geometry_confidence`, `structure_confidence`, `geometry_score`, `structure_score`, `table_quality_score` bị loại khỏi artifacts đang hoạt động vì không có downstream consumer và dễ bị hiểu nhầm là thành phần của BM25, Soft hoặc SG-STR. Các điểm này vẫn có thể tồn tại nội bộ trong parser để thực hiện validation trước khi tạo chunk.

Giữ lại `lexical_score` và `base_score` vì chúng là dữ liệu xếp hạng thực sự. Thay đổi chỉ là schema-only: không đổi thành viên pool, thứ tự, điểm BM25, Gold, provenance semantics hoặc support annotation. Pool được khóa lại bằng hash mới; manifest thực nghiệm lịch sử giữ nguyên hash lần chạy cũ và chỉ bổ sung liên kết tương đương tới lock hiện tại. Người dùng tiếp tục tự commit/push; agent không commit.

\n
