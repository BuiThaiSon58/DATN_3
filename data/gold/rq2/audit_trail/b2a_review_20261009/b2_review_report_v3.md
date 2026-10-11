# B2A — FINAL HUMAN APPROVAL AND FREEZE v3

Ngày freeze: 2026-10-10.

B2A is frozen after human approval of all 16 eligible difficult-query requirements and human approval of the two semantic exclusions. This does not imply that the full RQ2 Gold dataset is complete.

Tất cả 16 eligible difficult queries đã HUMAN_APPROVED; Q051/Q058 là HUMAN_APPROVED_EXCLUSION khỏi RQ2, vẫn nằm nguyên trong RQ1. Không gộp exclusions vào human-approved evidence requirements.

RQ1 canonical population = 87; RQ2 eligible = 85; excluded = 2. B2A: 18 records, 16 resolved, 2 excluded, 0 unresolved, 0 pending PDF, tổng required evidence units vẫn là 57.

| Query | Units | Operation | Status | Human review |
|---|---:|---|---|---|
| Q004 | 5 | ENUMERATE | RESOLVED | HUMAN_APPROVED |
| Q007 | 7 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q008 | 4 | ENUMERATE | RESOLVED | HUMAN_APPROVED |
| Q020 | 1 | LOOKUP | RESOLVED | HUMAN_APPROVED |
| Q033 | 2 | PERCENT_CHANGE | RESOLVED | HUMAN_APPROVED |
| Q041 | 2 | DIFFERENCE | RESOLVED | HUMAN_APPROVED |
| Q046 | 2 | DIFFERENCE | RESOLVED | HUMAN_APPROVED |
| Q051 | null | DIFFERENCE | EXCLUDED_AMBIGUOUS_QUERY | HUMAN_APPROVED_EXCLUSION |
| Q058 | null | DIFFERENCE | EXCLUDED_AMBIGUOUS_QUERY | HUMAN_APPROVED_EXCLUSION |
| Q060 | 2 | COMPARE | RESOLVED | HUMAN_APPROVED |
| Q063 | 2 | COMPARE | RESOLVED | HUMAN_APPROVED |
| Q064 | 2 | DIFFERENCE | RESOLVED | HUMAN_APPROVED |
| Q070 | 6 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q071 | 2 | COMPARE | RESOLVED | HUMAN_APPROVED |
| Q074 | 5 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q082 | 5 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q084 | 5 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q089 | 5 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |

## Approved cleanup

- Q046: chỉ thay arithmetic note. Signed/absolute difference đều cần cùng hai cash-flow operands; Gold không ép quy ước dấu mà canonical query chưa quy định. Không đổi requirements, operation hoặc source basis.
- Q060/Q063: chỉ xóa residue mức lương cá nhân, lương và thưởng và diễn giải label ghép không thuộc hai query. Giữ hai số dư chi phí lãi vay/khuyến mại phải trả tại hai ngày, không đổi sang expense flow.
- Q007/Q008/Q070/Q084 giữ nguyên toàn bộ approved v2 record, gồm descriptions và unit counts 7/4/6/5.
- Q051/Q058 giữ nguyên reason và required_evidence_units=null; chỉ đổi review status thành HUMAN_APPROVED_EXCLUSION. rq2_exclusions.jsonl giữ nguyên bytes và tiếp tục authoritative.

## Human-approved guideline rules

1. Closed enumeration: Nếu source xác định closed list N conditions và query hỏi những điều kiện nào, mỗi substantive condition là một unit.
2. Narrative policy: Tách theo substantive policy dimensions, không theo số sentence hoặc clause.
3. General + specific rule: General principle và specific rule có thể là hai units riêng khi specific rule bổ sung thông tin không suy ra đầy đủ từ general rule và thiếu nó làm answer materially incomplete.
4. Calculation: Operands là evidence units; phép tính hoặc kết luận suy ra không phải unit riêng.
5. Ambiguous canonical semantics: Nếu intended financial fact không thể uniquely recover trước experiment, query có thể bị loại khỏi RQ2 nhưng phải giữ nguyên trong RQ1.
6. Arithmetic convention independence: Nếu ambiguity chỉ nằm ở cách biểu diễn derived arithmetic result (signed hay absolute difference) nhưng operands không đổi, không để ambiguity đó làm thay đổi evidence-unit Gold.

## Preservation and validation

PASS: 80 protected files giữ nguyên SHA-256. V1, v2 và authoritative exclusions giữ nguyên hash; canonical query text/order/IDs/provenance không đổi.

Protected RQ1 outcomes chỉ được byte-hash để kiểm tra bất biến, không đọc/diễn giải làm annotation evidence. Không chạy retrieval, ranking, metrics, experiment hoặc statistical tests.

- PASS: 18_exact_unique_B2A_IDs_in_same_order
- PASS: 16_eligible_resolved
- PASS: 2_excluded
- PASS: 0_unresolved
- PASS: 0_pending_PDF
- PASS: 57_total_required_units
- PASS: 16_HUMAN_APPROVED_resolutions
- PASS: 2_HUMAN_APPROVED_EXCLUSION
- PASS: excluded_units_null
- PASS: authoritative_exclusions_unchanged_semantics
- PASS: Q007_Q008_Q070_Q084_records_identical_to_approved_v2
- PASS: Q046_only_note_and_approval_metadata_changed
- PASS: canonical_RQ1_population_87
- PASS: Q051_Q058_present_in_RQ1
- PASS: RQ2_eligible_population_85
- PASS: query_text_unchanged
- PASS: numeric_narrative_unit_types_and_unique_IDs
- PASS: Q004_unit_count_5
- PASS: Q007_unit_count_7
- PASS: Q008_unit_count_4
- PASS: Q020_unit_count_1
- PASS: Q033_unit_count_2
- PASS: Q041_unit_count_2
- PASS: Q046_unit_count_2
- PASS: Q060_unit_count_2
- PASS: Q063_unit_count_2
- PASS: Q064_unit_count_2
- PASS: Q070_unit_count_6
- PASS: Q071_unit_count_2
- PASS: Q074_unit_count_5
- PASS: Q082_unit_count_5
- PASS: Q084_unit_count_5
- PASS: Q089_unit_count_5
- PASS: Q060_no_cross_query_residue
- PASS: Q060_only_authorized_text_cleanup
- PASS: Q063_no_cross_query_residue
- PASS: Q063_only_authorized_text_cleanup
- PASS: all_other_unit_descriptions_preserved
- PASS: v2_summary_baseline_57_units
- PASS: queries_hash_unchanged
- PASS: protected_RQ1_files_unchanged
- PASS: v1_preserved
- PASS: v2_preserved
- PASS: no_retrieval_run
- PASS: no_ranking_run
- PASS: no_RQ2_metrics_run
- PASS: no_experiment_run
- PASS: no_method_outcome_used_to_modify_Gold

## Freeze scope

B2A đã freeze sau approval của toàn bộ 16 requirements sets và hai semantic exclusions. Full RQ2 Gold chưa hoàn thành vì 69 B2B queries chưa annotate. Không tạo candidate→unit labels, không tính pool sufficiency, Coverage@k hoặc Sufficiency@k trong bước này.

B2A FINAL HUMAN APPROVAL AND FREEZE COMPLETE
