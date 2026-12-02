# C2 v1.13 — Vòng chẩn đoán và sửa lỗi có mục tiêu cuối

## 1. Phạm vi và nguyên tắc

Vòng này chỉ dùng development records. Không mở held-out test, không ghi canonical prediction, không đổi model hoặc hyperparameters và không khóa C2. `v1.13` vẫn có trạng thái development mở.

## 2. Audit 30 generation của cột thứ hai ở v1.12

Toàn bộ 30 raw Stage 2 generations của 10 giá trị `value_index=1` đã được kiểm tra. Kết quả:

| Nguyên nhân | Samples |
| --- | ---: |
| Selector chọn sai child header | 12/30 |
| Chọn đúng header nhưng sinh sai kỳ | 18/30 |
| Mapping đúng nhưng validator loại nhầm | 0/30 |

Mười hai lỗi selector tập trung ở bốn record `R000084`, `R000228`, `R000310`, `R000338`. Temporal cue nằm trong nhãn của một dòng dữ liệu như “lũy kế”, “năm nay”, “đầu năm”; selector dòng nhận dòng đó là temporal rồi lấy giá trị số làm header token. Mười tám sample còn lại đã chọn đúng header của cột hai nhưng sao chép năm/ngày từ cột đầu hoặc tạo sai start/end.

Artifacts:

- `logs/c2/audit_v1_12_value1/value1_generation_audit.jsonl`
- `logs/c2/audit_v1_12_value1/value1_generation_audit_summary.json`

## 3. Sửa lỗi có mục tiêu

Các thay đổi không dựa trên held-out:

1. Giữ detector dòng ở recall cao nhưng chỉ cho token thực sự thuộc biểu thức thời gian vào child candidates.
2. Không cho numeric value trên một dòng có temporal cue trong row label trở thành header token.
3. Thêm source text trực tiếp vào từng `target_child_header_candidate_lines` để Qwen đọc đúng ngày/năm của target.
4. Tính `unique_column_mapping` từ các mapping được phát hành thay vì ghi hằng `true`.
5. Từ chối POINT khi hai ngày nguồn nằm trong nhóm child candidate liền kề, kể cả OCR làm mất hoặc sai từ nối “Từ”.

Logic tương ứng được kiểm tra trực tiếp tại `scripts/c2/c2_core.py`: lọc temporal token ở dòng 273–353; child candidate payload ở dòng 416; kiểm tra hai ngày đối với POINT ở dòng 770; grounding period từ parent/child citations ở dòng 920–924; và tính unique columns ở dòng 1103. Prompt target-specific nằm tại `prompts/c2/stage2.txt`, dòng 22–28.

Unit tests cuối: `29 passed`. Fixture bao gồm POINT/RANGE, header hai dòng, parent–child year-to-date, parent scope, sai cột và phép tính `unique_column_mapping`.

## 4. Audit selector trên toàn development

Selector v1.13 được audit tĩnh trên toàn bộ Gold development:

| Chỉ số | Kết quả |
| --- | ---: |
| Development records | 285 |
| Value mappings | 570 |
| Canonical period có thể khôi phục từ candidates | 570/570 |
| Không thể khôi phục từ candidates | 0/570 |

Đây là Gold-assisted selector audit, không phải accuracy của Qwen. Held-out test không được kiểm tra.

Artifacts:

- `logs/c2/audit_v1_13_dev_selector/selector_value_audit.jsonl`
- `logs/c2/audit_v1_13_dev_selector/selector_audit_summary.json`

## 5. Pilot độc lập v1.13

Mười record được khai báo trước khi sửa và chưa xuất hiện trong prior inference logs: `R000070`, `R000124`, `R000166`, `R000194`, `R000208`, `R000249`, `R000254`, `R000292`, `R000320`, `R000351`.

Inference ban đầu phát hành 11 mapping, trong đó 10 đúng và một false accept tại `R000194/value 0`. Header có hai ngày nhưng OCR làm sai từ “Từ”; Qwen phát hành POINT tại start date và validator cũ không nhận ra range context. Sau khi bổ sung kiểm tra hai ngày, 60 raw responses được replay mà không gọi model lại.

Kết quả sau replay:

| Chỉ số | Kết quả |
| --- | ---: |
| Record COMPLETE | 2/10 |
| Record ABSTAIN | 8/10 |
| Value MAPPED | 10/20 |
| Mapping đúng | 10/10 |
| False accept | 0/10 |
| `value_index=0` mapped | 8/10 |
| `value_index=1` mapped | 2/10 |
| Valid samples | 30/60 |
| Invalid samples | 30/60 |

Trong 30 invalid samples sau replay: 17 không chứng minh được canonical period từ header, 10 có canonical period/contract không hợp lệ và 3 bị từ chối đúng do POINT không phù hợp với hai ngày nguồn.

Artifacts:

- `logs/c2/pilot_dev_10_unseen_v1_13_20261105/`
- `logs/c2/pilot_dev_10_unseen_v1_13_validator_replay_20261105/`
- `logs/c2/audit_v1_13_value1/`

## 6. Trạng thái bảy vấn đề

| Vấn đề | Trạng thái sau v1.13 |
| --- | --- |
| Cột thứ hai 0/10 mapped | Cải thiện lên 2/10 nhưng vẫn là hạn chế rất cao |
| Temporal normalization | Vẫn là nút thắt chính; phần lớn lỗi còn lại do Qwen sinh sai kỳ từ header đúng |
| Coverage thấp | Tăng từ 5/20 lên 10/20; 2/10 dòng COMPLETE, vẫn là baseline selective |
| Parent–child nhiều tầng | Validator đã qua synthetic fixture; chưa có Gold dev parent header thực để chứng minh model thành công trên PDF thật |
| Validator chưa đủ rộng | Không false accept sau replay trên pilot này; mẫu vẫn nhỏ và chưa phải bảo đảm toàn cục |
| Selector chưa tổng quát hóa | Đã đạt 570/570 trên development Gold; chưa kiểm tra held-out |
| Source chưa phục hồi được | Đã có snapshot đầy đủ source/prompt/config/tests/schema/manifests, nhưng trạng thái là development mở, không khóa |

## 7. Kết luận

C2 v1.13 có thể được mô tả là một baseline selective ở development: source grounding và validator đã rõ ràng hơn, selector không còn là nút thắt trên dev, và pilot cuối không còn false accept sau replay. Tuy nhiên, khả năng suy luận temporal của Qwen3-4B—đặc biệt cột so sánh—vẫn thấp. Không nên tiếp tục tối ưu trên các pilot đã xem. C2 chưa khóa và chưa chạy held-out; quyết định thời điểm khóa/chạy test thuộc về nghiên cứu viên.
