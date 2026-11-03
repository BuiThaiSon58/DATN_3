# RQ2 — Raw Evidence Sufficiency Metrics

> **DEVELOPMENT/AUDIT, chưa phải kết quả chính thức.** Manifest hiện có `support_mapping_final=false`, `evaluation_ready=false`, `whole_RQ2_gold_final=false`.

## Phạm vi

Run dùng 81 query, 155 evidence units và `human_support_sets`; đọc các ranking BM25, Hard/Soft Extracted và Hard/Soft SG-STR, nhưng không đọc PDF, source eligibility hoặc value-period recovery output chi tiết. Hard ranking không được backfill.

## Kết quả trên toàn bộ 81 query

| Phương pháp | k | Macro Coverage@k | Sufficiency Rate@k | Δ Coverage | Δ Sufficiency | Mới đủ | Bị mất |
|---|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 1 | 0.1944 | 0.1852 | +0.0000 | +0.0000 | 0 | 0 |
| BM25 | 3 | 0.2397 | 0.2222 | +0.0000 | +0.0000 | 0 | 0 |
| BM25 | 5 | 0.3064 | 0.2840 | +0.0000 | +0.0000 | 0 | 0 |
| BM25 | 10 | 0.3829 | 0.3580 | +0.0000 | +0.0000 | 0 | 0 |
| BM25 | 30 | 0.5409 | 0.5062 | +0.0000 | +0.0000 | 0 | 0 |
| HARD_EXTRACTED | 1 | 0.2644 | 0.2469 | +0.0700 | +0.0617 | 7 | 2 |
| HARD_EXTRACTED | 3 | 0.2644 | 0.2469 | +0.0247 | +0.0247 | 6 | 4 |
| HARD_EXTRACTED | 5 | 0.2718 | 0.2469 | -0.0346 | -0.0370 | 6 | 9 |
| HARD_EXTRACTED | 10 | 0.2842 | 0.2593 | -0.0988 | -0.0988 | 5 | 13 |
| HARD_EXTRACTED | 30 | 0.2842 | 0.2593 | -0.2568 | -0.2469 | 0 | 20 |
| SOFT_EXTRACTED | 1 | 0.2397 | 0.2222 | +0.0453 | +0.0370 | 3 | 0 |
| SOFT_EXTRACTED | 3 | 0.3434 | 0.3210 | +0.1037 | +0.0988 | 8 | 0 |
| SOFT_EXTRACTED | 5 | 0.4274 | 0.4074 | +0.1210 | +0.1235 | 11 | 1 |
| SOFT_EXTRACTED | 10 | 0.4940 | 0.4568 | +0.1111 | +0.0988 | 8 | 0 |
| SOFT_EXTRACTED | 30 | 0.5409 | 0.5062 | +0.0000 | +0.0000 | 0 | 0 |
| HARD_SGSTR | 1 | 0.2767 | 0.2593 | +0.0823 | +0.0741 | 7 | 1 |
| HARD_SGSTR | 3 | 0.2891 | 0.2716 | +0.0494 | +0.0494 | 7 | 3 |
| HARD_SGSTR | 5 | 0.2965 | 0.2716 | -0.0099 | -0.0123 | 7 | 8 |
| HARD_SGSTR | 10 | 0.3088 | 0.2840 | -0.0741 | -0.0741 | 6 | 12 |
| HARD_SGSTR | 30 | 0.3088 | 0.2840 | -0.2321 | -0.2222 | 0 | 18 |
| SOFT_SGSTR | 1 | 0.2397 | 0.2222 | +0.0453 | +0.0370 | 3 | 0 |
| SOFT_SGSTR | 3 | 0.3434 | 0.3210 | +0.1037 | +0.0988 | 8 | 0 |
| SOFT_SGSTR | 5 | 0.4150 | 0.3951 | +0.1086 | +0.1111 | 10 | 1 |
| SOFT_SGSTR | 10 | 0.4940 | 0.4568 | +0.1111 | +0.0988 | 8 | 0 |
| SOFT_SGSTR | 30 | 0.5409 | 0.5062 | +0.0000 | +0.0000 | 0 | 0 |

## First Sufficient Rank

Chỉ tổng hợp trên các query đạt sufficient trong ranking tương ứng; query không đủ được báo cáo riêng, không gán rank giả.

| Phương pháp | Query đủ | Query chưa đủ | Mean FSR | Median FSR | Min–Max |
|---|---:|---:|---:|---:|---:|
| BM25 | 41 | 40 | 8.1707 | 4.0 | 1–29 |
| HARD_EXTRACTED | 21 | 60 | 1.2381 | 1.0 | 1–6 |
| SOFT_EXTRACTED | 41 | 40 | 3.9512 | 2.0 | 1–25 |
| HARD_SGSTR | 23 | 58 | 1.2609 | 1.0 | 1–6 |
| SOFT_SGSTR | 41 | 40 | 3.9756 | 2.0 | 1–25 |

## Frozen Top-30

- Pool-sufficient: 41/81 (0.5062).
- Pool-insufficient: 40/81.

## Lưu ý

- Đây là raw/representation sufficiency theo support annotation hiện tại.
- Có 3 singleton PARTIAL đã được phê duyệt như derived support và được giữ theo Gold hiện tại.
- Các cột Δ, mới đủ và bị mất được suy ra trực tiếp từ raw metrics.
- Chỉ công bố chính thức sau khi freeze support mapping và mở evaluation gate.

## Biểu đồ

Sáu nhóm biểu đồ tái lập nằm trong `charts/`: Coverage@k, Sufficiency@k, delta so với BM25, chuyển trạng thái sufficient, First Sufficient Rank và pool sufficiency.

## Integrity

- Pool SHA-256: `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f` — PASS.
- Lock SHA-256: `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be` — PASS.
- Hash input trước/sau giống nhau — PASS.
