# Quy tắc gán nhãn hỗ trợ bằng chứng RQ2

Bộ quy tắc dùng chính thức cho phần annotation. Định nghĩa các phép suy luận nằm trong `inference_rules.json`; không dùng các bản cũ. Chốt quy tắc không đồng nghĩa chấp nhận các nhóm bằng chứng đang được đề xuất.

## 1. Phạm vi

Giữ nguyên 81 query, 155 đơn vị thông tin và 30 ứng viên cố định cho mỗi query. Không sửa yêu cầu, loại trừ query, thêm ứng viên hoặc chạy lại truy hồi, xếp hạng, đánh giá trong bước gán nhãn.

Đọc câu hỏi và mô tả từng đơn vị, kiểm tra văn bản và ngữ cảnh ứng viên. Không quyết định nhãn dựa vào phương pháp, thứ hạng, điểm số, mức liên quan RQ1 hoặc đáp án mong đợi. Mã C01–C30 chỉ nhận diện trong từng query, không phải thứ hạng.

## 2. Các tệp nhập kết quả

Trong `../support_annotation/`, bộ làm việc hiện hành gồm bảy tệp theo chức năng:

- `blinded_worklist.jsonl`: đọc câu hỏi, yêu cầu từng đơn vị và nội dung 30 ứng viên; không nhập nhãn vào đây.
- `pair_support_review.jsonl`: nhập `proposed_label`, `support_type`, căn cứ và nhận xét sau khi đối chiếu nguồn.
- `unit_support_draft.jsonl`: `support_sets` giữ nhóm nháp còn lưu được; nhập lựa chọn của người gán nhãn vào `human_support_sets` và nhận xét vào `review_note`.
- `needs_review.jsonl`: chỉ lưu nội dung thực sự còn cần kiểm tra, không nhập quyết định hay ghi chú kết luận riêng tại đây.
- `inference_audit.json`: giữ nhóm tái dựng/suy ra, quy tắc, toán hạng, biểu thức, kết quả, điều kiện và giới hạn; không có trường quyết định riêng.
- `inference_rules.jsonl`: bản JSONL đồng bộ với `../rules/inference_rules.json`, không phải một bộ định nghĩa khác.
- `annotation_guideline.md`: bản hướng dẫn đồng bộ với tệp này, không phải bản v1.3 cũ được phục hồi nguyên trạng.

Hai tệp `annotate.json` và `evidence.json` còn giữ làm nguồn nội dung để dựng lại các tệp trên; không nhập kết quả song song vào đó. Khi tiếp tục annotation, chỉ sửa các tệp làm việc tương ứng. Không cần trạng thái, người/ngày duyệt hoặc lịch sử. Mã query/đơn vị/đoạn/vấn đề chỉ dùng để đối chiếu đúng nội dung giữa các tệp.

Kết luận và căn cứ lựa chọn nhóm chỉ nhập ở `human_support_sets` và `review_note` của unit. `support_reason` giải thích nhãn từng pair. Không dùng `human_decision` trong needs_review hoặc inference_audit. Ghi chú OCR/PDF đã có được giữ nguyên nội dung ở `review_note` của unit, không tự biến thành chấp nhận nhóm suy ra.

Khi một nghi vấn đã thực sự được giải quyết và kết luận được thể hiện rõ ở unit, bỏ mục tương ứng khỏi needs_review. Không tự xoá mục chỉ vì `human_support_sets` khác null, có nhãn FULL ở một đoạn khác, phép tính khớp, hay đã xác minh riêng lỗi OCR. Nếu còn điều kiện áp dụng, cách kết hợp hoặc mâu thuẫn chưa rõ, giữ nghi vấn; không coi nhóm chưa chắc chắn là đã giải quyết.

Nội dung nguồn trong worklist được dựng từ các ứng viên còn giữ, giữ nguyên mã Cxx, mã đoạn, văn bản, trang và ngữ cảnh. Các bản ghi JSONL được ngăn bằng một dòng trống giữa các query. Không coi đây là khôi phục nguyên trạng những trường đã bị xoá.

Cột nhãn từng pair của bản cũ không còn: `proposed_label` và `support_type` được để `null`, không tự khôi phục bằng suy đoán hoặc xem thiếu gợi ý là NONE. Căn cứ, thông tin đã có/thiếu và gợi ý singleton còn lưu được vẫn giữ để người gán nhãn đối chiếu. `needs_review` chứa nghi vấn nội dung hiện còn và các đơn vị chưa có nhóm nháp; không phải danh sách issue cũ nguyên trạng.

Các nhãn cho phép: `FULL`, `PARTIAL`, `NONE`, `NEEDS_REVIEW`. Loại hỗ trợ: `DIRECT_SUPPORT`, `RECONSTRUCTED_SUPPORT`, `DERIVED_SUPPORT`, `PARTIAL_SUPPORT`, `NONE`, `NEEDS_REVIEW`. Khi chưa nhập nhãn để `null`, không tự coi là NONE. FULL phải đủ yêu cầu; PARTIAL phải nêu phần đã có, phần thiếu và nguyên nhân. Hai đoạn riêng lẻ PARTIAL có thể tạo thành một nhóm đủ, nhưng nhóm AND không tự làm từng đoạn thành FULL.

## 3. Nhóm đầy đủ và tối thiểu

Trong `unit_support_draft.jsonl`, `support_sets` là nhóm nháp được tái tạo; `human_support_sets` là lựa chọn của người gán nhãn. Các quy ước `null`/`[]` dưới đây áp dụng cho lựa chọn của người gán nhãn. Danh sách nháp rỗng không chứng minh không có bằng chứng. Tệp làm việc dùng `chunk_id` thật; ví dụ Cxx chỉ minh họa và phải được đối chiếu qua worklist khi nhập nhóm.

```json
{"support_sets": [["C03"], ["C04", "C13"]], "note": "Căn cứ của các nhóm được lựa chọn."}
```

Ví dụ chỉ minh họa cách viết, không phải kết luận cho query cụ thể. Các nhóm là HOẶC; các đoạn trong nhóm là VÀ. C03 tự đủ hoặc C04 và C13 cùng đủ.

- `null`: chưa điền hoặc còn nghi vấn, chưa thể quyết định.
- `[]`: đã kiểm tra đủ phạm vi và các cách kết hợp, không có nhóm hỗ trợ đầy đủ hợp lệ.
- Danh sách nhóm: những nhóm đủ, tối thiểu đã được người gán nhãn lựa chọn.

Đọc đủ 30 ứng viên và xét các nhóm thay thế, không dừng ở nhóm đầu tiên. Nhóm tối thiểu nghĩa là bỏ bất kỳ đoạn nào cũng không còn đủ. Không giữ nhóm lớn chứa nhóm nhỏ đã đủ, không lặp đoạn hoặc lặp nhóm. Một đoạn có thể hỗ trợ nhiều đơn vị; nhiều đoạn có thể hỗ trợ một đơn vị. Lặp lại cùng thông tin không tăng độ đầy đủ.

Không biến danh sách gợi ý rỗng thành kết luận thiếu bằng chứng. Khi còn nghi vấn, giữ `null` và ghi cần kiểm tra gì.

## 4. Cách hỗ trợ

| Loại | Điều kiện |
|---|---|
| Trực tiếp (`DIRECT_SUPPORT`) | Một đoạn chứa đầy đủ thông tin đơn vị yêu cầu. |
| Tái dựng (`RECONSTRUCTED_SUPPORT`) | Các đoạn liên kết rõ ràng khôi phục nội dung bị chia đoạn/bảng/tiêu đề, không tự tạo dữ kiện thiếu. |
| Suy ra (`DERIVED_SUPPORT`) | Một hoặc nhiều đoạn đủ toán hạng cho đúng quy tắc và thỏa mọi điều kiện áp dụng. |
| Một phần | Có thông tin hữu ích nhưng chưa đủ; không đưa đoạn riêng lẻ vào nhóm đầy đủ. |

Cột nhãn pair trong bộ dựng lại đang trống; chỉ điền sau khi đối chiếu nội dung. Dùng nhận xét để giải thích phần thiếu/cách kết hợp. Không chấm hỗ trợ một phần thành 0,5 đơn vị, không đưa nhóm chưa đủ vào lựa chọn nhóm hỗ trợ cuối.

## 5. Số liệu và diễn giải

Với `NUMERIC_FACT`, xác lập đúng doanh nghiệp, tài liệu, phạm vi hợp nhất/riêng, chỉ tiêu/vai trò tài chính, ngày/khoảng thời gian, đơn vị/hệ số và dấu. Một giá trị bảng phải có hàng + cột + giá trị, không chỉ số đúng. Phân biệt giá gốc/thuần, tổng/chi tiết, số dư/phát sinh, quý/lũy kế. Kỳ báo cáo không thay kỳ của giá trị; thời điểm không đồng nghĩa khoảng thời gian.

Với `NARRATIVE_ASSERTION`, giữ đủ ý nghĩa, điều kiện, ngoại lệ, phạm vi và phủ định có ý nghĩa, không cần giống nguyên văn. Chỉ ghép đoạn có liên kết xác định, không ghép tùy ý vì cùng chủ đề. Không suy nhân quả hoặc suy phủ định từ việc không tìm thấy thông tin.

## 6. Hai cấp tính toán

`UNIT_DERIVATION` xác lập một đơn vị. `ANSWER_COMPOSITION` kết hợp các đơn vị đã có để trả lời câu hỏi, không tự tạo hỗ trợ cho đơn vị thiếu.

| Quy tắc | Phiên bản | Phạm vi |
|---|---|---|
| `DIFFERENCE` | 1.0 | Ghép đáp án: giá trị mới trừ cũ, giữ chiều và dấu. |
| `PERCENT_CHANGE` | 1.0 | Ghép đáp án: chênh lệch chia giá trị gốc, mẫu khác 0. |
| `RATIO` | 1.0 | Ghép đáp án: tử chia mẫu đúng vai trò, mẫu khác 0. |
| `SUM` | 1.0 | Ghép đáp án: cộng thành phần đầy đủ, không chồng lấn. |
| `INVENTORY_NET_FROM_GROSS_AND_ALLOWANCE` | 1.0 | Suy ra đơn vị: tồn kho trước dự phòng cộng dự phòng có dấu. |
| `SUM_COMPONENTS_TO_UNIT_TOTAL` | 1.1 | Suy ra đơn vị: tổng xác định từ ít nhất hai thành phần có căn cứ. |

Không dùng `SUM_COMPONENTS_TO_UNIT_TOTAL` 1.0. SUM ghép đáp án không thay SUM suy ra đơn vị. Không thêm đơn vị kết quả hoặc sửa thao tác `LOOKUP` đã chốt. So sánh/thay đổi/tỷ lệ phải có đủ từng toán hạng. Phép tính không xác định, chẳng hạn mẫu 0, cần ghi riêng và không làm biến mất bằng chứng về các toán hạng. Gốc âm cần xem xét diễn giải, không tự đổi mẫu hay lấy trị tuyệt đối.

## 7. Suy ra giá trị tồn kho

Chỉ dùng `inventory_net = inventory_gross + inventory_allowance_signed` khi đúng chế độ/mẫu báo cáo và quan hệ mã 140 = 141 + 142 được áp dụng. Kiểm tra cho từng tài liệu, không suy chỉ từ năm trên câu hỏi.

Toán hạng cùng doanh nghiệp, nguồn, phạm vi, ngày, tiền tệ và hệ số; đúng tồn kho trước dự phòng mã 141 và dự phòng cho tồn kho đó mã 142, không phải chi phí dự phòng hay biến động dòng tiền. Số trong ngoặc là âm; cộng số có dấu, không trừ số âm lần nữa. Không có thành phần thiếu hoặc mâu thuẫn chưa xử lý.

## 8. SUM để xác lập đơn vị tổng

Chỉ dùng cho đơn vị `NUMERIC_FACT` đã chốt có mục tiêu là một tổng xác định. Không dùng cho mệnh đề diễn giải, số bất kỳ, phép trừ/tỷ lệ hoặc quan hệ kế toán chưa quy định.

Trước khi chọn nhóm, kiểm tra:

1. Mọi toán hạng nằm trong ứng viên cố định, không lấy từ đáp án hoặc bổ sung từ PDF.
2. Đúng tổng mục tiêu, hàng/cột, nguồn, phạm vi, kỳ, đơn vị/hệ số và vai trò trước/sau điều chỉnh.
3. Danh sách thành phần có căn cứ đóng, đầy đủ; không thiếu hàng, chồng lấn hoặc cộng tổng phụ với chi tiết.
4. Đúng dấu và quan hệ thành phần–tổng; phép cộng không tự chứng minh quan hệ đó.
5. Cộng chính xác bằng số nguyên hoặc Decimal, không tự đặt sai số, đổi dấu hay làm tròn để khớp kết quả.
6. Giải quyết mâu thuẫn với tổng trực tiếp, không tự ưu tiên số cộng được.
7. Nhóm đủ và tối thiểu; cùng tiêu chuẩn cho mọi query/phương pháp.

Kiểm tra toán hạng, biểu thức và điều kiện áp dụng trong `inference_audit.json`. Ghi kết luận cùng căn cứ lựa chọn nhóm một lần tại `review_note` của đơn vị và điền `human_support_sets` khi đã đủ căn cứ. Không nhập quyết định riêng vào inference_audit hoặc needs_review. Biểu thức sẵn có chỉ là đề xuất để đối chiếu, không chứng minh đã chấp nhận nhóm.

## 9. PDF, OCR và mâu thuẫn

PDF/ảnh chỉ dùng khi cần kiểm tra chữ số, bố cục, tiêu đề hoặc liên kết cột. Không sửa văn bản ứng viên cố định, không bổ sung toán hạng thiếu từ PDF.

`ALLOW_VERIFIED_TOTAL_OCR_ONLY` cho phép xem xét nhóm SUM khi chỉ tổng trực tiếp bị OCR sai đã xác minh, còn mọi toán hạng có trong ứng viên đã được kiểm tra độc lập, đầy đủ và không chồng lấn. Đây không phải ngoại lệ cho mọi số sai. Mâu thuẫn nguồn thật hoặc chưa xác định nguyên nhân không được tự giải bằng SUM.

Q017 đã có ghi chú người dùng: tổng đúng trên PDF là 55.557.246.173.846 VND, không phải 55.857.246.173.846 VND. Đây chỉ là xác minh lỗi OCR của tổng. C21 chỉ được chọn làm nhóm suy ra sau khi kiểm tra riêng toán hạng, cột, danh sách thành phần và mọi điều kiện SUM; không tự coi C21 là bằng chứng trực tiếp đúng.

Giữ ghi chú đối chiếu này trong `review_note` của Q017/U1. Chỉ bỏ nghi vấn nào đã được giải quyết; việc xác minh tổng OCR không giải quyết thay nghi vấn về các toán hạng hoặc tính hợp lệ của SUM. Không sửa văn bản ứng viên hoặc tự thêm C21 vào nhóm hỗ trợ.

## 10. Kiểm tra và sử dụng

Kiểm tra kỹ thuật chỉ xác nhận cấu trúc, định danh đơn vị, thành viên ứng viên, tham chiếu quy tắc và tối thiểu theo bao hàm; không chứng minh ngữ nghĩa, OCR hoặc đã tìm hết nhóm thay thế. Không cần nhật ký, bản kê gán nhãn hoặc hệ thống trạng thái riêng.

Chạy `python -X utf8 scripts/rebuild_rq2_annotation_files.py --check` để kiểm tra bộ bảy tệp mà không sửa dữ liệu. Lệnh không có `--check` chỉ tạo bộ tệp khi chưa tồn tại, không ghi đè annotation. Bộ kiểm tra cũ đòi đầy đủ trạng thái/quyết định/truy vết không tương thích với bộ nội dung giản lược này. Chỉ tạo Gold hỗ trợ chuẩn và chạy đánh giá khi có yêu cầu riêng, sau khi hoàn tất nội dung gán nhãn.
