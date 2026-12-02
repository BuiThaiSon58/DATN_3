# Báo cáo audit điểm số và quyết định chọn lọc E1

## 1. Kết luận chính

Thực nghiệm tối ưu trọng số không cung cấp bằng chứng rằng cần thay bộ trọng số E1. Trong 878 Gold records, dòng đúng xuất hiện trong fixed Top-5 ở 862 records và baseline xếp đúng Top-1 cả 862 trường hợp:

\[
\text{Top-1 Accuracy}\mid_{\text{Gold in Top-5}}=862/862=100\%
\]

Top-1 accuracy toàn population là `862/878 = 98,18%`. Mười sáu lỗi còn lại là lỗi candidate recall, không phải lỗi sắp xếp của hàm trọng số. Vì vậy, thay đổi trọng số không thể khắc phục chúng.

Nghiên cứu giữ nguyên:

\[
S=0{,}25B+0{,}30L+0{,}40V+0{,}05T
\]

## 2. Điểm vận hành baseline

Với threshold `0,80` và unique margin `0,10`:

| Chỉ số | Kết quả |
|---|---:|
| Tổng records | 878 |
| Candidate recall@5 | 862 — 98,18% |
| Top-1 đúng trước gate | 862 — 98,18% |
| Chấp nhận đúng | 858 |
| Chấp nhận sai | 16 |
| ABSTAIN | 4 |
| Tổng chấp nhận | 874 — 99,54% |
| Wrong Acceptance Frequency | 16/878 — 1,82% |
| Selective Risk | 16/874 — 1,83% |
| Wilson 95% CI của Selective Risk | 1,13–2,95% |

`Wrong Acceptance Frequency` dùng toàn bộ population làm mẫu số. `Selective Risk` dùng số quyết định được chấp nhận làm mẫu số. Hai chỉ số không được dùng thay thế cho nhau.

## 3. Ý nghĩa của audit

Kết quả trước đây với trọng số development `(0,29; 0,65; 0,01; 0,05)` chỉ thay đổi ACCEPT/ABSTAIN: giảm chấp nhận sai nhưng đồng thời làm mất quyết định đúng. Nó không tăng Top-1 accuracy. Do đó cấu hình này không được áp dụng vào SG-STR và không được gọi là bộ trọng số tối ưu.

Nút thắt cần xử lý tiếp theo là:

1. Cải thiện candidate generation để đưa 16 dòng Gold còn thiếu vào pool.
2. Đánh giá chính sách ACCEPT/ABSTAIN bằng Selective Risk.
3. Bổ sung Gold `NO_MATCH` và `AMBIGUOUS`.
4. Kiểm tra trên PDF/doanh nghiệp chưa dùng trong phát triển.

## 4. Risk–Coverage Curve

![E1 Risk–Coverage Curve](e1_risk_coverage_curve.png)

- Trục ngang là tỷ lệ records được E1 chấp nhận.
- Trục dọc là tỷ lệ sai trong số records được chấp nhận.
- Mỗi điểm là một cặp threshold–margin chạy với trọng số baseline.
- Đường 1% chỉ là ngưỡng tham chiếu, không phải bảo đảm trên dữ liệu mới.

Biểu đồ dùng để chọn điểm vận hành ACCEPT/ABSTAIN, không dùng để chứng minh cải thiện localization accuracy. Điểm ở góc dưới bên phải tốt hơn vì vừa giữ coverage cao vừa có risk thấp.

## 5. Heatmap threshold–margin

![E1 Threshold–Margin Sensitivity](e1_threshold_margin_heatmap.png)

- Heatmap trái thể hiện tỷ lệ toàn population vừa định vị đúng vừa được chấp nhận.
- Heatmap phải thể hiện Selective Risk.
- Threshold cao hơn thường làm E1 từ chối nhiều hơn.
- Margin cao hơn yêu cầu Top-1 cách Top-2 rõ hơn.

Heatmap chỉ khảo sát chính sách quyết định với trọng số baseline cố định. Nếu một cấu hình giảm risk bằng cách từ chối thêm nhiều dòng đúng, đó là đánh đổi safety–coverage chứ không phải cải thiện xếp hạng.

## 6. Giới hạn

- Candidate pool là fixed Top-5 do baseline sinh.
- Gold hiện chỉ gồm `UNIQUE_MATCH` và mới ở trạng thái first-pass.
- Các PDF thuộc open development data.
- Các dòng trong cùng PDF không độc lập thống kê hoàn toàn.
- Tỷ lệ quan sát không bảo đảm hiệu năng trên PDF mới.

## 7. Quyết định

Giữ nguyên trọng số E1 hiện tại. Không tiếp tục tối ưu trọng số trên population này. Thư mục này được giữ như audit tái lập cho kết luận âm tính và khảo sát chính sách chọn lọc.
