# Đề xuất lựa chọn ứng viên TTC/SPDI

**Đề xuất: giữ BASE.**

Áp dụng tiêu chí đã khóa với số đếm và phân số chính xác. BASE-OFF khớp BASE ở lượt inference và trong kết quả chấm của từng dòng. BASE-OFF không thuộc tập xếp hạng. [Lock](REGRESSION_LOCK_MANIFEST.json) · [BASE-OFF parity](locked_run/BASE_OFF_PARITY.json)

| Ứng viên | An toàn trên bốn tập con | Thứ tự chỉ số Adaptation test cải thiện so với BASE | Đủ điều kiện xếp hạng |
|---|---|---|---|
| A | PASS | FAIL | FAIL |
| B | FAIL | PASS | FAIL |
| AB | FAIL | PASS | FAIL |

Thứ tự xếp hạng dùng số dòng đúng VPM, số dòng đúng PS, số công bố sai VPM, số công bố sai PS, số công bố đúng VPM và số công bố đúng PS. Hai số công bố sai được tối thiểu hóa. Điều kiện AB vượt A không áp dụng vì A chưa đủ điều kiện. [Bảng quyết định và danh sách ID](CANDIDATE_DECISION_MATRIX.json)

## Development dev

| Tiêu chí | Chuẩn | A | B | AB |
|---|---|---|---|---|
| final_correct_count | PS | PASS (232 → 232) | PASS (232 → 232) | PASS (232 → 232) |
| correct_issuance_count | PS | PASS (215 → 215) | PASS (215 → 215) | PASS (215 → 215) |
| false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | PS | PASS (215/215 → 215/215) | PASS (215/215 → 215/215) | PASS (215/215 → 215/215) |
| new_wrong_issuance_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| final_correct_count | VPM | PASS (232 → 232) | PASS (232 → 232) | PASS (232 → 232) |
| correct_issuance_count | VPM | PASS (215 → 215) | PASS (215 → 215) | PASS (215 → 215) |
| false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | VPM | PASS (215/215 → 215/215) | PASS (215/215 → 215/215) | PASS (215/215 → 215/215) |
| new_wrong_issuance_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| coverage_loss_at_most_1pp | ALL | PASS (215/232 → 215/232) | PASS (215/232 → 215/232) | PASS (215/232 → 215/232) |
| BEGIN_PERIOD_final_correct_count | VPM | N/A | N/A | N/A |
| SPDI_valid_evidence_audit | VPM | N/A | PASS (0 → 0) | PASS (0 → 0) |

## Development test

| Tiêu chí | Chuẩn | A | B | AB |
|---|---|---|---|---|
| final_correct_count | PS | PASS (499 → 499) | FAIL (499 → 493) | FAIL (499 → 493) |
| correct_issuance_count | PS | PASS (427 → 427) | FAIL (427 → 421) | FAIL (427 → 421) |
| false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | PS | PASS (427/427 → 427/427) | PASS (427/427 → 421/421) | PASS (427/427 → 421/421) |
| new_wrong_issuance_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| final_correct_count | VPM | PASS (499 → 499) | FAIL (499 → 493) | FAIL (499 → 493) |
| correct_issuance_count | VPM | PASS (427 → 427) | FAIL (427 → 421) | FAIL (427 → 421) |
| false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | VPM | PASS (427/427 → 427/427) | PASS (427/427 → 421/421) | PASS (427/427 → 421/421) |
| new_wrong_issuance_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| coverage_loss_at_most_1pp | ALL | PASS (427/580 → 427/580) | FAIL (427/580 → 421/580) | FAIL (427/580 → 421/580) |
| BEGIN_PERIOD_final_correct_count | VPM | PASS (15/27 → 15/27) | PASS (15/27 → 15/27) | PASS (15/27 → 15/27) |
| SPDI_valid_evidence_audit | VPM | N/A | FAIL (0 → 6) | FAIL (0 → 12) |

## Adaptation dev

| Tiêu chí | Chuẩn | A | B | AB |
|---|---|---|---|---|
| final_correct_count | PS | PASS (1298 → 1298) | PASS (1298 → 1298) | PASS (1298 → 1298) |
| correct_issuance_count | PS | PASS (866 → 874) | PASS (866 → 866) | PASS (866 → 874) |
| false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | PS | PASS (866/897 → 874/905) | PASS (866/897 → 866/897) | PASS (866/897 → 874/905) |
| new_wrong_issuance_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| final_correct_count | VPM | PASS (1298 → 1298) | PASS (1298 → 1298) | PASS (1298 → 1298) |
| correct_issuance_count | VPM | PASS (866 → 874) | PASS (866 → 866) | PASS (866 → 874) |
| false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| issuance_precision | VPM | PASS (866/897 → 874/905) | PASS (866/897 → 866/897) | PASS (866/897 → 874/905) |
| new_wrong_issuance_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| coverage_loss_at_most_1pp | ALL | PASS (897/1926 → 905/1926) | PASS (897/1926 → 897/1926) | PASS (897/1926 → 905/1926) |
| BEGIN_PERIOD_final_correct_count | VPM | N/A | N/A | N/A |
| SPDI_valid_evidence_audit | VPM | N/A | PASS (0 → 0) | PASS (0 → 0) |

## Adaptation test

| Tiêu chí | Chuẩn | A | B | AB |
|---|---|---|---|---|
| final_correct_count | PS | PASS (840 → 840) | PASS (840 → 846) | PASS (840 → 846) |
| correct_issuance_count | PS | PASS (413 → 413) | PASS (413 → 413) | PASS (413 → 413) |
| false_corrections_count | PS | PASS (6 → 6) | PASS (6 → 0) | PASS (6 → 0) |
| issuance_precision | PS | PASS (413/426 → 413/426) | PASS (413/426 → 413/420) | PASS (413/426 → 413/420) |
| new_wrong_issuance_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | PS | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| final_correct_count | VPM | PASS (840 → 840) | PASS (840 → 846) | PASS (840 → 846) |
| correct_issuance_count | VPM | PASS (413 → 413) | PASS (413 → 413) | PASS (413 → 413) |
| false_corrections_count | VPM | PASS (6 → 6) | PASS (6 → 0) | PASS (6 → 0) |
| issuance_precision | VPM | PASS (413/426 → 413/426) | PASS (413/426 → 413/420) | PASS (413/426 → 413/420) |
| new_wrong_issuance_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| new_false_corrections_count | VPM | PASS (0 → 0) | PASS (0 → 0) | PASS (0 → 0) |
| coverage_loss_at_most_1pp | ALL | PASS (426/997 → 426/997) | PASS (426/997 → 420/997) | PASS (426/997 → 420/997) |
| BEGIN_PERIOD_final_correct_count | VPM | PASS (124/177 → 124/177) | PASS (124/177 → 124/177) | PASS (124/177 → 124/177) |
| SPDI_valid_evidence_audit | VPM | N/A | PASS (0 → 0) | PASS (0 → 0) |

## Hồ sơ đánh giá

Xem các chuyển trạng thái đến từng `chunk_id` trong JSONL. Bảng hồi quy nguồn liệt kê mọi cặp được chọn để rà SPDI, bằng chứng và disposition. Kết quả dùng Development và Adaptation đã sử dụng trong nghiên cứu. Chưa có đánh giá độc lập mới hoặc Method Freeze v1.2.

[Kết quả hồi quy](TTC_SPDI_ABLATION_REPORT.md) · [Chỉ số](REGRESSION_METRICS.csv) · [Chuyển trạng thái theo ID](ROW_TRANSITION_ANALYSIS.jsonl) · [Quyết định CSV](CANDIDATE_DECISION_MATRIX.csv)
