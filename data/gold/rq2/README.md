# Dữ liệu RQ2

## Dữ liệu chuẩn đã chốt

- `query_requirements.jsonl`: 81 query, 155 đơn vị thông tin, giữ nguyên nội dung đã phê duyệt.
- `rq2_exclusions.jsonl`: 6 query bị loại, không thay đổi tập 87 query RQ1.
- `manifest.json`: bản kê của yêu cầu và loại trừ đã chốt, không phải bản kê annotation hỗ trợ.

Chưa có `unit_support.jsonl` chuẩn và chưa chạy thí nghiệm RQ2. Không dùng bản nháp hoặc tự đọc đệ quy dữ liệu làm Gold cuối.

## Bộ quy tắc và annotation đang dùng

```text
rules/
├── annotation_guideline.md
└── inference_rules.json

support_annotation/
├── blinded_worklist.jsonl
├── pair_support_review.jsonl
├── unit_support_draft.jsonl
├── needs_review.jsonl
├── inference_audit.json
├── inference_rules.jsonl
├── annotation_guideline.md
├── annotate.json                  # nguồn nội dung trước khi dựng lại, không nhập song song
└── evidence.json                  # nguồn ứng viên trước khi dựng lại
```

`rules/` là bộ quy tắc đã chốt, gồm hướng dẫn và sáu quy tắc hiện hành. Chấp nhận định nghĩa quy tắc không tự chấp nhận bất kỳ nhóm bằng chứng cụ thể nào. Nguồn trích dẫn và trang cần thiết vẫn giữ trong bộ quy tắc; không lưu bản quy tắc cũ hoặc nhật ký phê duyệt.

Bộ bảy tệp theo chức năng đã được dựng lại từ nội dung còn giữ được, không phải khôi phục nguyên trạng bản cũ:

- Đọc yêu cầu và nguồn trong `blinded_worklist.jsonl` (4.650 bản ghi, 155 đơn vị × 30 ứng viên).
- Nhập nhãn và căn cứ tại `pair_support_review.jsonl`. Nhãn pair cũ đã mất nên để `null`, không tự xem là NONE. Các căn cứ và gợi ý singleton còn giữ được vẫn có để đối chiếu.
- Kiểm tra nhóm nháp `support_sets`, nhập lựa chọn vào `human_support_sets` và nhận xét vào `review_note` của `unit_support_draft.jsonl` (155 đơn vị). Dùng `chunk_id` thật, không nhập trực tiếp Cxx vào tệp nhóm.
- `needs_review.jsonl` chỉ giữ những vấn đề chưa giải quyết. Kết luận và căn cứ giải quyết ghi ở `review_note` của unit, không ghi quyết định riêng tại đây. Chỉ bỏ mục thực sự đã được giải quyết, không tự đóng nghi vấn vì đã có một nhóm được chọn.
- Kiểm tra 15 nhóm tái dựng/suy ra tại `inference_audit.json`; tệp chỉ giữ quy tắc, dữ kiện, phép tính và giới hạn, không có trường quyết định riêng. Kết luận lựa chọn nhóm nằm ở `human_support_sets` và `review_note` của unit. Q017/C21 không được tự thêm vào nhóm chỉ từ xác minh OCR.
- `inference_rules.jsonl` và `annotation_guideline.md` là bản đồng bộ từ `rules/`, không phải hai bộ quy tắc khác nhau hoặc bản v1.3 cũ được khôi phục.

`annotate.json` và `evidence.json` giữ nguyên nội dung làm nguồn của lần dựng lại, không nhập kết quả song song vào đó. Không tạo nhật ký, bản kê, trạng thái hoặc lịch sử. Mã vấn đề/nhóm chỉ để đối chiếu nội dung giữa các tệp, không phải chứng nhận phê duyệt. Không tự chấp nhận nhóm hoặc tạo Gold cuối.

Ghi chú từng nằm trong `human_decision` được bảo toàn tại `review_note` của unit. Hai tệp needs_review và inference_audit không dùng trường này nữa. Đặc biệt, kết quả kiểm tra OCR Q017 chỉ xác minh số trên PDF, không tự chấp nhận phép SUM.

- `human_support_sets = null`: chưa quyết định hoặc còn nghi vấn.
- `human_support_sets = []`: đã kiểm tra đủ, không có nhóm hỗ trợ đầy đủ.
- Các nhóm là HOẶC, các đoạn trong một nhóm là VÀ. Nhóm nháp rỗng không phải kết luận thiếu bằng chứng.

Mỗi nhóm phải tối thiểu, đúng nguồn/kỳ/phạm vi và đủ thông tin của đơn vị. Các nhóm suy ra phải đáp ứng đúng quy tắc; PDF chỉ kiểm tra, không bổ sung dữ kiện thiếu vào ứng viên.

## Kiểm tra kỹ thuật

```powershell
python -X utf8 scripts/rebuild_rq2_annotation_files.py --check
python -X utf8 -m unittest discover -s scripts -p test_rebuild_rq2_annotation_files.py
```

Kiểm tra không sửa dữ liệu, không tự chấp nhận gợi ý, không chốt Gold và không chạy truy hồi, xếp hạng hoặc chỉ số. Các script của quy trình annotation cũ không áp dụng cho cấu trúc này. `data/output/rq2/` tiếp tục được giữ trống.
