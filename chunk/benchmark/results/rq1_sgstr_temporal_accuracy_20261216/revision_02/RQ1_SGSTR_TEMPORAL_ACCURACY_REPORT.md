# SG-STR trên corpus RQ1 sau khi hoàn tất chú giải

Gold revision 02 hoàn tất rà soát **1.114 dòng bảng của 8 PDF**. Bật SG-STR tăng độ chính xác tập kỳ trên toàn bộ dòng bảng từ **71,54% lên 75,04%**, tăng **3,50 điểm phần trăm**. Trên 1.099 dòng biểu diễn được đúng một kỳ cho mỗi giá trị, độ chính xác ánh xạ toàn dòng tăng từ **71,25% lên 74,80%**, tăng **3,55 điểm phần trăm**.

| Phép đo | Số đơn vị | SG-STR OFF | SG-STR ON | Chênh lệch |
|---|---:|---:|---:|---:|
| PS-EM trên toàn bộ dòng bảng | 1.114 | 797 · 71,54% | 836 · 75,04% | +3,50 điểm % |
| VPM-EM trên dòng có một kỳ cho mỗi ô | 1.099 | 783 · 71,25% | 822 · 74,80% | +3,55 điểm % |
| Accuracy kỳ theo từng ô trên cùng 1.099 dòng | 2.398 | 1.634 · 68,14% | 1.787 · 74,52% | +6,38 điểm % |
| VPM-EM trên dòng bảng có mặt trong pool BM25 Top-100 | 637 | 446 · 70,02% | 478 · 75,04% | +5,02 điểm % |

PS-EM yêu cầu tập kỳ của dòng khớp nguồn. VPM-EM yêu cầu mọi giá trị của dòng gắn đúng kỳ tại đúng vị trí. Cả hai phép đo dùng cùng chunks và đầu ra SG-STR đã lưu. Gold được xác minh và ghi checksum trước khi chấm revision 02. Các chỉ số trên đo kỳ số liệu của corpus RQ1. Chỉ số truy hồi và xếp hạng được tính ở thí nghiệm riêng.

## Chú giải 37 dòng còn lại của revision 01

- **22 dòng số dư đầu kỳ.** Ảnh dòng nguồn xác nhận thứ tự hai cột. Ba PDF VNM xác nhận niên độ bắt đầu ngày 01/01 ở các trang vật lý 17, 22 và 23 tương ứng. Cột hiện hành của cả 22 dòng có đối chiếu số dư đúng khoản mục với cột ghi ngày trực tiếp. Trong 8 dòng VNM hợp nhất Q2/2026, cột so sánh cũng khớp giá trị và khoản mục tại cột 01/01/2025 của PDF VNM hợp nhất Q2/2025. Ở 14 dòng còn lại, ngày của cột so sánh được xác định theo vai trò Số dư đầu kỳ trong chính bảng, mốc niên độ in trong PDF và cách báo cáo trình bày đầu kỳ so sánh. Nếu bỏ 14 dòng phụ thuộc liên kết phạm vi này khỏi phép chấm, VPM-EM vẫn tăng **3,59 điểm phần trăm** trên 1.085 dòng.
- **14 dòng có hai ngày cùng áp dụng.** Bảng vốn cổ phần ở VNM Q1/2025 trang 42, Q2/2025 trang 54 và Q2/2026 trang 59 in hai ngày dưới một tiêu đề cha. Mỗi giá trị số cổ phiếu, VND hoặc tỷ lệ được chú giải với cả hai ngày.
- **Một dòng có hai vai trò.** VNM hợp nhất Q2/2025 trang 61 in một giá trị cho cả số cổ phiếu đầu kỳ và số cổ phiếu bình quân gia quyền trong kỳ. Gold lưu đồng thời ngày đầu kỳ và khoảng sáu tháng cho giá trị đó.

15 dòng có nhiều kỳ hoặc vai trò được tính vào PS-EM trên toàn corpus và nằm ngoài mẫu số VPM-EM một kỳ cho mỗi ô. Cả hai nhánh khớp tập kỳ trên 14/15 dòng này.

## Thay đổi kết quả

SG-STR sửa đúng 58 dòng và làm sai 19 dòng vốn đúng, tăng ròng **39 dòng đúng**. Cả hai nhánh đều sai ở 22 dòng số dư đầu kỳ bổ sung. SG-STR áp dụng hiệu chỉnh ở 13 dòng trong nhóm này. Trong các ví dụ VNM Q2/2026 trang 39, 41 và 42, kết quả chuyển từ khoảng sáu tháng thành ngày 30/06, trong khi nhãn nguồn của dòng số dư đầu kỳ là ngày 01/01.

[Gold revision 02](../../../../../data/gold/rq1/sgstr_temporal/revision_02/value_period_gold.jsonl) · [Chú giải 37 dòng](../../../../../data/gold/rq1/sgstr_temporal/revision_02/annotation_followup.jsonl) · [Manifest chú giải](../../../../../data/gold/rq1/sgstr_temporal/revision_02/ANNOTATION_MANIFEST.json) · [Chỉ số JSON](ACCURACY_SUMMARY.json) · [Kết quả từng dòng](ROW_RESULTS.jsonl)
