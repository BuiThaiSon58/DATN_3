# RQ2 — Main Metrics Audit

**Kết quả tổng thể:** `PASS`

## Raw Gold và derived singleton

| Unit | Rule/application | Kết quả |
|---|---|---|
| Q017/U1 | `SUM_COMPONENTS_TO_UNIT_TOTAL` / `Q017_U1_APPLICATION_01` | PASS |
| Q026/U1 | `BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES` / `APPLICATION_Q026_U1_C27` | PASS |
| Q026/U2 | `BALANCE_SHEET_TOTAL_ASSETS_FROM_TOTAL_RESOURCES` / `APPLICATION_Q026_U2_C27` | PASS |

Ba raw pair vẫn là `PARTIAL`; singleton chỉ được chọn ở cấp unit qua rule/application đã duyệt.

Kiểm tra này xác nhận tính nhất quán giữa pair support, unit support, rule registry và application audit. Căn cứ PDF đã được lưu trong annotation; audit metric này không mở lại PDF.

## Candidate set và Hard filtering

- Soft Extracted và Soft SG-STR: 81/81 query có đúng cùng 30 candidate với frozen BM25; mismatch = 0.
- HARD_EXTRACTED: effective length min=0, mean=3.22, max=25; vì Hard không backfill, coverage có thể giảm khi support bị lọc.
- HARD_SGSTR: effective length min=0, mean=3.46, max=25; vì Hard không backfill, coverage có thể giảm khi support bị lọc.

## Pool population và macro/micro

- `POOL_SUFFICIENT_ONLY` gồm đúng 41 query, SHA-256 danh sách `933c6c0821be0daf1152aff2dfeb274d95c9114a58a32b70d91a6961d3486944`.
- Population được tính một lần từ frozen Top-30; mọi ranking chỉ là permutation hoặc subset của pool.
- Macro Pool Coverage (query-weighted): **0.5409**.
- Micro Pool Coverage (unit-weighted): **0.5290** = 82/155 units.

## Paired bootstrap và McNemar

Bootstrap dùng 10.000 lần lấy mẫu lại theo query cho chênh lệch Coverage; McNemar exact dùng hai nhóm discordant của Sufficiency. Đây là phân tích thăm dò, chưa hiệu chỉnh multiple comparisons.

| Method | k | Δ Coverage | Bootstrap 95% CI | New/Lost | McNemar p |
|---|---:|---:|---:|---:|---:|
| HARD_EXTRACTED | 1 | +0.0700 | [+0.0000, +0.1481] | 7/2 | 0.1797 |
| HARD_EXTRACTED | 3 | +0.0247 | [-0.0494, +0.0988] | 6/4 | 0.7539 |
| HARD_EXTRACTED | 5 | -0.0346 | [-0.1284, +0.0593] | 6/9 | 0.6072 |
| HARD_EXTRACTED | 10 | -0.0988 | [-0.2025, +0.0000] | 5/13 | 0.0963 |
| HARD_EXTRACTED | 30 | -0.2568 | [-0.3531, -0.1605] | 0/20 | <0.0001 |
| SOFT_EXTRACTED | 1 | +0.0453 | [+0.0082, +0.0947] | 3/0 | 0.2500 |
| SOFT_EXTRACTED | 3 | +0.1037 | [+0.0444, +0.1728] | 8/0 | 0.0078 |
| SOFT_EXTRACTED | 5 | +0.1210 | [+0.0469, +0.2049] | 11/1 | 0.0063 |
| SOFT_EXTRACTED | 10 | +0.1111 | [+0.0494, +0.1827] | 8/0 | 0.0078 |
| SOFT_EXTRACTED | 30 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1.0000 |
| HARD_SGSTR | 1 | +0.0823 | [+0.0165, +0.1564] | 7/1 | 0.0703 |
| HARD_SGSTR | 3 | +0.0494 | [-0.0247, +0.1235] | 7/3 | 0.3438 |
| HARD_SGSTR | 5 | -0.0099 | [-0.1062, +0.0864] | 7/8 | 1.0000 |
| HARD_SGSTR | 10 | -0.0741 | [-0.1778, +0.0272] | 6/12 | 0.2379 |
| HARD_SGSTR | 30 | -0.2321 | [-0.3284, -0.1457] | 0/18 | <0.0001 |
| SOFT_SGSTR | 1 | +0.0453 | [+0.0082, +0.0947] | 3/0 | 0.2500 |
| SOFT_SGSTR | 3 | +0.1037 | [+0.0420, +0.1753] | 8/0 | 0.0078 |
| SOFT_SGSTR | 5 | +0.1086 | [+0.0370, +0.1827] | 10/1 | 0.0117 |
| SOFT_SGSTR | 10 | +0.1111 | [+0.0494, +0.1827] | 8/0 | 0.0078 |
| SOFT_SGSTR | 30 | +0.0000 | [+0.0000, +0.0000] | 0/0 | 1.0000 |

## Pairwise query-level differences

Danh sách đầy đủ query mới đủ, bị mất và không đổi nằm trong `pairwise_query_differences.json`. Độ dài Hard theo từng query nằm trong `hard_effective_ranking_lengths.csv`.
