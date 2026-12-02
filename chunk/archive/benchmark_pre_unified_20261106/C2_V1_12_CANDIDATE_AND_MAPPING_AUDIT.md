# C2 v1.12 — Candidate Recall, Mapping Verification và Development Reopened

## 1. Phạm vi

Audit này chỉ dùng dữ liệu `dev`. Không chạy held-out test, không ghi vào `predictions/qwen3_4b_output.jsonl`, không thay đổi Gold, model hoặc hyperparameters. Mục tiêu là tách riêng bốn nguồn lỗi: OCR, selector, suy luận Qwen và validator.

Phiên bản của lượt kiểm tra là `c2_prompt_v1_12`. Snapshot lịch sử được nhận diện bằng SHA-256 trong `configs/c2_v1_12_snapshot_manifest.json`; manifest này chỉ bảo toàn provenance, không khóa source. Git commit chỉ ghi trạng thái repository nền và không đại diện đầy đủ cho các file C2 chưa commit.

## 2. Audit candidate recall trên 15 record dev

Tập audit gồm 15 record và 30 giá trị: `R000113`, `R000137`, `R000141`, `R000165`, `R000183`, `R000224`, `R000225`, `R000230`, `R000248`, `R000260`, `R000271`, `R000275`, `R000302`, `R000303`, `R000317`. Tập này có bảng POINT, bảng quý RANGE và ba bảng RANGE có header trải trên hai dòng (`R000183`, `R000248`, `R000317`).

Kết quả sau sửa selector:

| Kiểm tra | Kết quả |
| --- | ---: |
| Giá trị được audit | 30 |
| Header đúng tồn tại trong OCR/context | 30/30 |
| Kỳ Gold có thể khôi phục từ child candidates | 30/30 |
| Gold token IDs khớp chính xác child candidates | 16/30 |

Chỉ số `16/30` không phải recall ngữ nghĩa: Gold token IDs ở một số record bao gồm token bên trái rộng hơn header cột, trong khi selector chỉ giữ token thuộc numeric column. Vì vậy tiêu chí chính là canonical period có được hỗ trợ bởi một dòng hoặc tổ hợp các dòng child candidates hay không; tiêu chí này đạt `30/30`.

Bảng kiểm toán từng giá trị nằm tại:

`logs/c2/audit_v1_11_candidate_recall_static/candidate_value_audit.jsonl`

File chứa các trường đã yêu cầu: `record_id`, `value_index`, `header_present_in_ocr`, `header_in_stage2_context`, `header_in_candidates_exact`, `parent_scope_valid`, `model_selected_correct_header`, `model_period_correct`, `validator_decision`, `validator_reason`, `final_vote` và `failure_owner`.

Phân loại nguyên nhân trước/sau sửa:

- OCR không làm mất kỳ đúng trong 30 giá trị được audit.
- v1.9 bỏ sót sáu giá trị của ba header RANGE hai dòng vì chỉ giữ dòng gần nhất.
- v1.9 nhận nhầm `Thặng dư` thành tín hiệu “tháng” ở hai giá trị của `R000225`.
- v1.10 sửa hai lỗi trên nhưng ghép tùy ý hai dòng temporal ở xa nhau, làm tiêu đề trang lọt vào child candidates.
- v1.11/v1.12 chỉ ghép hai dòng liền kề theo hình học; recall canonical period vẫn là `30/30`.

## 3. Xác minh 11 mapping đã phát hành ở pilot v1.9

Mười một mapping thuộc tám record của pilot tổng quát v1.9 đã được đối chiếu theo cột, header, loại kỳ, ngày và PDF/Gold dev:

| Kiểm tra | Kết quả |
| --- | ---: |
| Đúng numeric column | 11/11 |
| Đúng canonical period | 11/11 |
| Header được chọn hỗ trợ đúng kỳ | 11/11 |
| Đã đối chiếu PDF | 11/11 |
| Mapping được validator chấp nhận nhưng sai PDF | 0/11 |

Các record tương ứng là `R000137`, `R000141`, `R000165`, `R000224`, `R000230`, `R000271`, `R000302`, `R000303`. Những mapping này dùng single-level/composite column header; không có parent header Gold độc lập cần mở rộng phạm vi. Vì Gold dev không annotate parent header cho 285 record, audit không suy diễn `parent_scope_valid=true` cho trường hợp nhiều tầng chưa có nhãn. Parent chỉ được ghi `PDF_VERIFIED_VALID`, `NOT_APPLICABLE_*` hoặc trạng thái chưa xác minh.

## 4. Các lỗi được sửa có kiểm soát

Không đổi Qwen3-4B, model digest, temperature, `top_p`, `top_k`, seeds, `num_ctx` hoặc voting policy. Các thay đổi chỉ nằm ở grounding và safety:

1. Không nhận bare `thang` sau Unicode folding; chỉ nhận biểu thức thời gian rõ ràng.
2. Gán token vào cột bằng tâm bbox thay vì mọi giao nhau bbox.
3. Cho phép header RANGE trải trên hai dòng chỉ khi hai dòng liền kề theo hình học.
4. Không ghép tiêu đề trang ở xa với header cột.
5. Child header phải thuộc candidate set của đúng cột.
6. Canonical period chỉ được chứng minh từ parent/child header citations, không từ token evidence phụ.
7. Parent quá xa child bị từ chối vì chưa đủ bằng chứng về phạm vi.
8. `POINT_IN_TIME` bị từ chối khi context có duration/RANGE cue.
9. `RANGE` phải có `start < end`; một ngày không được biểu diễn thành range suy biến.

Các kết luận về logic trên được kiểm tra trực tiếp tại `scripts/c2/c2_core.py`: nhận diện temporal candidate ở dòng 257; nhóm hai dòng liền kề ở dòng 339–376; kiểm tra phạm vi parent ở dòng 554–598; chuẩn hóa RANGE ở dòng 602–611; ngữ nghĩa POINT ở dòng 714; và ràng buộc child/header evidence ở dòng 847–882. Quy tắc model-facing tương ứng nằm trong `prompts/c2/stage2.txt`, dòng 23–27.

Unit tests cuối: `25 passed`.

## 5. Kiểm tra false accept qua các phiên bản

| Phiên bản | Nhóm dev | Mapping phát hành | Đúng kỳ | False accept | Kết luận |
| --- | ---: | ---: | ---: | ---: | --- |
| v1.10 | 10 record / 20 value | 10 | 6 | 4 | Không khóa; tiêu đề trang bị ghép với header cột |
| v1.11 | 10 record / 20 value | 9 | 8 | 1 | Không khóa; chấp nhận RANGE có start=end |
| v1.12 | 10 record / 20 value | 5 | 5 | 0 | Đạt safety pilot; coverage thấp |

Hai nhóm v1.11 và v1.12 được khai báo record IDs trước khi sửa tương ứng. Gold chỉ được mở sau inference để chấm kết quả.

## 6. Pilot độc lập cuối v1.12

Pilot v1.12 chạy trên 10 record/20 giá trị chưa xuất hiện trong các log inference trước thời điểm khai báo:

`R000084`, `R000117`, `R000151`, `R000196`, `R000228`, `R000238`, `R000253`, `R000310`, `R000334`, `R000338`.

Kết quả:

| Chỉ số | Giá trị |
| --- | ---: |
| Record COMPLETE | 0/10 |
| Record ABSTAIN | 10/10 |
| Value MAPPED | 5/20 |
| Value ABSTAIN | 15/20 |
| Mapping đúng cột | 5/5 |
| Mapping đúng kỳ | 5/5 |
| False accept | 0/5 |
| Valid Stage 2 samples | 14/60 |
| Invalid Stage 2 samples | 46/60 |

Trong 46 sample bị loại, 37 sample không chứng minh được canonical period từ header nguồn và 9 sample vi phạm ngữ nghĩa/contract khác. Không request nào bị giới hạn độ dài; `done_reason=stop` cho 70/70 request; `thinking=false` có hiệu lực.

Tất cả record đều có quyết định dòng `ABSTAIN` vì không record nào ánh xạ đủ cả hai giá trị. Điều này không phủ nhận năm mapping đúng ở cấp giá trị, nhưng cho thấy coverage của C2 hiện thấp và phải được báo cáo cùng safety.

Artifacts:

- `logs/c2/pilot_dev_10_unseen_v1_12_20261105/run_manifest.json`
- `logs/c2/pilot_dev_10_unseen_v1_12_20261105/normalized_output.jsonl`
- `logs/c2/pilot_dev_10_unseen_v1_12_20261105/raw_stage2_generations.jsonl`
- `logs/c2/pilot_dev_10_unseen_v1_12_20261105/generation_audit.jsonl`

## 7. Trạng thái hiện tại và giới hạn

Trạng thái khóa development của `v1.12` đã được gỡ theo quyết định của nghiên cứu viên. C2 hiện ở trạng thái **development reopened**; có thể tiếp tục thay đổi prompt, selector và validator trên development. Snapshot SHA-256 cũ chỉ phục vụ truy vết. Đây chưa phải kết quả held-out và chưa phải canonical prediction; held-out test không được dùng để điều chỉnh phương pháp.

Phiên bản đạt mục tiêu không phát hành mapping sai trong pilot cuối, nhưng chưa chứng minh được coverage tốt trên bảng nhiều tầng. Ba record RANGE hai dòng trong audit xác nhận candidate recall sau sửa, song chưa có mapping v1.12 độc lập được phát hành trên chính nhóm này để chứng minh model xử lý thành công. Do đó kết luận hợp lệ hiện tại là: lỗi OCR/selector trong tập audit đã được tách rõ; validator an toàn hơn; 11 mapping v1.9 đã xác minh đúng; C2 v1.12 thận trọng nhưng abstain cao.
