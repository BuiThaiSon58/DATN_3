# Báo cáo tổng hợp thực nghiệm tối ưu E1

## 1. Mục tiêu

E1 là bước định vị dòng dữ liệu nguồn trong PDF trước khi khôi phục kỳ ở E2. Mỗi dòng OCR được chấm theo bốn tín hiệu:

\[
S = w_BB + w_LL + w_VV + w_TT, \qquad w_B+w_L+w_V+w_T=1
\]

- `B` — bbox: mức khớp theo vị trí dọc giữa candidate và dòng OCR.
- `L` — row label: mức tương đồng giữa nhãn dòng candidate và nhãn dòng OCR.
- `V` — ordered values: mức khớp của chuỗi giá trị theo đúng thứ tự.
- `T` — table title: mức tương đồng của tiêu đề bảng.

Thực nghiệm nhằm giảm số dòng được chấp nhận sai trong khi duy trì tỷ lệ định vị đúng cao. Chính sách lựa chọn là **safety-first**: ưu tiên cấu hình có `wrong accepted rate ≤ 1%`, sau đó tối đa hóa tỷ lệ chấp nhận đúng.

## 2. Dữ liệu và phạm vi

- Gold định vị dòng nguồn: **878 records**.
- Records join được với candidate pool: **878/878**.
- Candidate pool được bổ sung thêm **66 records AAM**.
- Gold đúng xuất hiện trong Top-5 ở **862/878 records — 98,18%**.
- Có **16 records** mà dòng Gold không xuất hiện trong Top-5; tối ưu trọng số không thể phục hồi chúng.

Tất cả 878 Gold records hiện mang nhãn `UNIQUE_MATCH`. Population chưa chứa `NO_MATCH` và `AMBIGUOUS`, nên chưa đủ để đánh giá toàn diện quyền từ chối của E1.

## 3. Quy trình tối ưu

1. Join Gold và fixed candidate pool theo `chunk_id`.
2. Xác định candidate đúng bằng bbox dòng nguồn đã được xác minh.
3. Chạy coarse simplex grid với bước `0,05` — **1.771 cấu hình**.
4. Chạy fine search bước `0,01` trong lân cận ±`0,05` của coarse winner — **491 cấu hình**.
5. Giữ bộ trọng số tốt nhất và thử **25** tổ hợp threshold–margin:
   - Threshold: `0,70`, `0,75`, `0,80`, `0,85`, `0,90`.
   - Unique margin: `0,00`, `0,05`, `0,10`, `0,15`, `0,20`.
6. Giữ nguyên các gate E1: `value_score ≥ 0,75`; `label_score ≥ 0,70` hoặc `bbox_score ≥ 0,60`; Top-1 đạt threshold và cách Top-2 ít nhất unique margin.

## 4. Kết quả định lượng

| Chỉ số | Baseline | Cấu hình được chọn | Thay đổi |
|---|---:|---:|---:|
| Top-1 accuracy | 98,18% | 98,18% | 0,00 điểm % |
| Acceptance rate | 99,54% | 97,27% | −2,28 điểm % |
| Correct accepted rate | 97,72% | 96,36% | −1,37 điểm % |
| Accepted precision | 98,17% | 99,06% | +0,89 điểm % |
| Wrong accepted rate | 1,82% | 0,91% | −0,91 điểm % |
| Số chấp nhận đúng | 858 | 846 | −12 |
| Số chấp nhận sai | 16 | 8 | −8 |

Baseline:

\[
S_{base}=0{,}25B+0{,}30L+0{,}40V+0{,}05T
\]

Cấu hình được chọn trên development:

\[
S_{dev}=0{,}29B+0{,}65L+0{,}01V+0{,}05T
\]

Threshold và unique margin được chọn vẫn là `0,80` và `0,10`.

Tối ưu không tăng Top-1 accuracy. Lợi ích chính là giảm số chấp nhận sai từ 16 xuống 8. Đổi lại, E1 từ chối thêm 20 records và số chấp nhận đúng giảm từ 858 xuống 846. Đây là đánh đổi giữa an toàn và coverage.

Trọng số `ordered_values=0,01` cần được diễn giải thận trọng: trên fixed candidate pool hiện tại, row label phân biệt phần lớn dòng cạnh tranh, còn giá trị có thể lặp giữa nhiều dòng. Kết quả này chưa chứng minh tín hiệu giá trị không quan trọng trên PDF mới.

## 5. Optimization History Plot

![E1 Weight Optimization History](e1_optimization_history.png)

- Trục ngang là thứ tự cấu hình: coarse search trước, fine search sau đường đứt đứng.
- Trục dọc là `correct accepted rate`: tỷ lệ records vừa định vị đúng vừa được E1 chấp nhận.
- Mỗi chấm là một bộ trọng số; màu biểu diễn `wrong accepted rate`.
- Đường xanh là nghiệm an toàn tốt nhất tích lũy, chỉ xét cấu hình có wrong accepted không vượt 1%.

Ở giai đoạn đầu, nhiều cấu hình có correct accepted thấp. Khi search đi vào vùng đặt trọng số cao hơn cho bbox và row label, kết quả tăng nhanh rồi ổn định quanh 96%. Fine search không tạo bước cải thiện lớn, cho thấy nghiệm gần bão hòa trong vùng khảo sát.

Đường xanh không phải accuracy thuần túy; nó đồng thời yêu cầu định vị đúng và đủ tin cậy để được chấp nhận.

## 6. Risk–Coverage Curve

![E1 Risk–Coverage Curve](e1_risk_coverage_curve.png)

- Trục ngang là coverage/acceptance rate.
- Trục dọc là selective risk: tỷ lệ sai trong số records được chấp nhận, bằng `1 − accepted precision`.
- Mỗi điểm là một cấu hình threshold–margin.
- Đường ngang 1% là giới hạn an toàn đặt trước.

Các điểm ở góc dưới bên phải là mong muốn nhất. Trên dữ liệu hiện tại:

- Coverage khoảng 95–97% đi kèm risk khoảng 0,7–0,95%.
- Coverage vượt khoảng 98% làm risk tăng lên khoảng 1,5%.
- Coverage gần 99% có risk khoảng 1,8%.

Threshold `0,80`, margin `0,10` đạt coverage **97,27%** và risk **0,94%**, dưới giới hạn 1%. Tăng coverage thêm khoảng 1–2 điểm phần trăm đòi hỏi chấp nhận risk vượt ngưỡng.

## 7. Heatmap threshold–margin

![E1 Threshold–Margin Sensitivity](e1_threshold_margin_heatmap.png)

Heatmap trái thể hiện correct accepted rate; heatmap phải thể hiện selective risk. Trục dọc là total-score threshold và trục ngang là unique margin.

### 7.1. Ảnh hưởng của threshold

- `0,70`: correct accepted khoảng 97,61%, risk khoảng 1,83%.
- `0,75`: correct accepted khoảng 97,27%, risk khoảng 1,50%.
- `0,80`: correct accepted khoảng 96,36%, risk khoảng 0,94%.
- `0,85`: correct accepted khoảng 94,99%, risk khoảng 0,71%.
- `0,90`: correct accepted khoảng 89,41%, risk khoảng 0,76%.

Threshold `0,80` là mức đầu tiên đưa risk xuống dưới 1% mà chưa làm coverage giảm quá mạnh. Tăng lên `0,85–0,90` làm mất thêm nhiều trường hợp đúng; risk tại `0,90` cũng không thấp hơn `0,85`, nên threshold cao hơn không mặc nhiên tốt hơn.

### 7.2. Ảnh hưởng của unique margin

Trong khoảng `0,00–0,10`, kết quả gần như không đổi. Tại `0,15–0,20`, correct accepted giảm nhẹ nhưng risk không cải thiện rõ. Điều này cho thấy phần lớn Top-1 và Top-2 đã cách nhau đủ xa, nên threshold ảnh hưởng mạnh hơn margin. Margin `0,10` hợp lý theo dữ liệu hiện tại nhưng chưa phải giá trị tối ưu duy nhất đã được chứng minh.

## 8. Kết luận

Tối ưu E1 hiện tại chủ yếu cải thiện tính chọn lọc, không cải thiện khả năng xếp đúng Top-1. Cấu hình development giảm một nửa số chấp nhận sai, từ 16 xuống 8, và đưa selective risk xuống dưới 1%, nhưng làm giảm 12 trường hợp chấp nhận đúng.

Kết luận phù hợp là: **bộ trọng số mới tạo điểm vận hành an toàn hơn trên fixed development population**, không phải E1 đã định vị chính xác hơn một cách tổng quát.

## 9. Giới hạn và quyết định áp dụng

- Candidate pool chỉ giữ Top-5 do baseline sinh; 16 Gold rows nằm ngoài pool không thể được cứu bằng tối ưu trọng số.
- Candidate hypotheses phụ thuộc baseline, nên kết quả chỉ hỗ trợ scoring và acceptance, chưa hỗ trợ end-to-end localization.
- Gold mới là first-pass và chỉ có `UNIQUE_MATCH`; chưa kiểm chứng đầy đủ `ABSTAIN` cho ca mơ hồ hoặc không có nguồn.
- Các PDF đều là open development data, không phải final blind test.
- Trọng số giá trị giảm còn `0,01` có nguy cơ bám đặc thù population.

Vì vậy, cấu hình được chọn chỉ được lưu như **development candidate configuration**, chưa tự động thay thế trọng số E1 trong SG-STR. Trước khi khóa cần đánh giá trên PDF/doanh nghiệp chưa dùng để tối ưu và bổ sung `NO_MATCH`, `AMBIGUOUS` vào Gold định vị nguồn.
