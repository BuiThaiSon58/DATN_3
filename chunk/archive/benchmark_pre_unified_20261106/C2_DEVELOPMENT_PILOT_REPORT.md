# C2 Development Pilot Report

## 1. Phạm vi

Pilot chạy `QWEN3_4B_C2` trên 20 record thuộc split development, gồm 40 target values. Tập được chọn trải đều theo độ dài prompt trong dải đại diện; không dùng Gold, extracted period, SG-STR prediction hoặc kết quả held-out để chọn record.

Run chính thức của pilot:

- prompt version: `c2_prompt_v1_4`;
- model: `qwen3:4b-q4_K_M`;
- model digest: `2bfd38a7daaf4b1037efe517ccb73d1a3bbd4822cf89f1a82be1569050a114e0`;
- Stage 1: `temperature=0`, `num_predict=256`, `num_ctx=32768`, `think=false`;
- Stage 2: `temperature=0.7`, `top_p=0.9`, `top_k=20`, ba seed cố định, `num_predict=1024`, `num_ctx=32768`, `think=false`;
- không chạy Gold evaluation.

## 2. Xác minh Ollama request

Client gửi `think` và `keep_alive` ở cấp request. `temperature`, `top_p`, `top_k`, `repeat_penalty`, `num_predict`, `num_ctx` và `seed` nằm trong `options`.

Toàn bộ 140 request của pilot có `thinking_present=false`. `/api/show` xác nhận model digest này hỗ trợ `think=false`, trong khi giá trị mặc định của model là `true`.

## 3. Kiểm tra `num_predict` Stage 1

Thử nghiệm riêng trên development record `R000067` cho thấy `num_predict=64` không đủ:

- `eval_count=64`;
- `done_reason=length`;
- JSON bị cắt giữa `evidence_token_ids` và không parse được.

Pilot ban đầu với 256 token vẫn phát hiện một model response liệt kê evidence IDs quá dài. Stage 1 schema/prompt sau đó được giới hạn tối đa 12 evidence IDs. Pilot `v1.4` có kết quả:

- 20/20 `DETERMINED`;
- 20/20 `done_reason=stop`;
- output token: min 58, max 159, median 152, mean 136,65;
- không có response bị cắt.

Kết luận: không thể dùng 64 token với JSON schema hiện tại. Giữ 256 là cần thiết và phải được ghi là điều chỉnh triển khai so với FINSTRUCT.

## 4. Context và offloading

Trong pilot đại diện:

| Stage | Prompt tokens min | max | median | mean |
|---|---:|---:|---:|---:|
| Stage 1 | 2.625 | 9.255 | 6.071 | 6.029,50 |
| Stage 2 | 3.316 | 10.132 | 6.822,50 | 6.958,20 |

Stress log chưa hoàn tất đã xử lý thành công prompt Stage 2 tới 25.265 token với `done_reason=stop`. Chưa có prompt nào vượt `num_ctx=32768` trong các run này.

Ollama `/api/ps` sau pilot báo:

- runtime size: 8.032.301.873 bytes;
- `size_vram`: 6.262.536.273 bytes;
- tỷ lệ VRAM quan sát: khoảng 77,97%;
- context length: 32.768.

Do đó cấu hình context 32K không đồng nghĩa toàn bộ runtime được xử lý trong VRAM.

## 5. Kết quả Stage 2 và voting

| Chỉ tiêu | Kết quả |
|---|---:|
| Stage 2 requests | 120 |
| Valid samples | 0 |
| Invalid samples | 120 |
| `INVALID_STAGE2_OUTPUT` | 118 |
| `INVALID_JSON` do `num_predict=1024` | 2 |
| Values `MAPPED` | 0/40 |
| Values `ABSTAIN` | 40/40 |
| Row `COMPLETE` | 0/20 |
| Row `ABSTAIN` | 20/20 |
| Phát hành value-period mapping | 0 |

Các lỗi validator có thể đồng thời xuất hiện trong một sample:

- 111 sample có canonical period không được các token đã trích dẫn hỗ trợ;
- 40 sample trích dẫn child-header token không nằm phía trên target row;
- nhiều sample trích dẫn token nằm ngoài numeric column đích;
- hai sample liệt kê evidence IDs quá dài, chạm 1.024 token và bị cắt JSON.

Vote được thực hiện trên chữ ký nguyên tử `(source_column_ordinal, canonical_period)`. Cần ít nhất 2/3 valid samples có cùng chữ ký. Pilot không có value nào đủ hai valid samples, vì vậy:

- `DISPUTED`: 40/40 values;
- `MAJORITY`: 0;
- `UNANIMOUS`: 0;
- selected vote: 0.

## 6. Runtime

- tổng thời gian: 1.923,30 giây, tương đương 32,06 phút;
- tổng request: 140;
- `done_reason=stop`: 138;
- `done_reason=length`: 2, đều ở Stage 2;
- thinking output: 0/140.

## 7. Kết luận phương pháp

Pilot xác nhận request config, tính tái lập theo seed, context logging và vote 2/3 được triển khai đúng. `num_predict=64` không phù hợp cho Stage 1; 256 token với giới hạn 12 evidence IDs hoạt động trên 20/20 development records.

Tuy nhiên C2 **chưa đủ điều kiện freeze hoặc chạy held-out**. Stage 2 hiện không tạo được bất kỳ source-grounded mapping hợp lệ nào trên pilot. Cần một vòng development riêng để làm rõ:

1. model không tuân thủ cách trích dẫn token/column hiện tại;
2. prompt source geometry chưa đủ rõ;
3. Stage 2 cần giới hạn evidence list để tránh output runaway;
4. validator cần được audit bằng synthetic/source-visible cases, không nới lỏng dựa trên Gold accuracy.

Không có cơ sở từ pilot này để quy kết `top_k=20` là nguyên nhân thất bại. Giữ `top_k=20` như tham số bổ sung đã khai báo trong giai đoạn chẩn đoán; không thử `top_k=40` trên held-out.

