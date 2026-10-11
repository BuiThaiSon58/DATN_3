# FINALIZE B2A — HUMAN-REVIEWED RESOLUTION v2

Ngày finalization: 2026-10-10. Áp dụng các quyết định human review được người dùng cung cấp; không chạy experiment hoặc đọc method outcome làm evidence.

RQ1 canonical population = 87. RQ2 eligible population = 85. RQ2 excluded = 2 (Q051, Q058). Không xóa hoặc sửa canonical query nào.

Trong 18 difficult queries: 16 eligible + resolved, 2 excluded, 0 unresolved, 0 PDF checks còn mở; 57 required evidence units. 69 query B2B chưa được annotate trong bước này.

V1 được giữ nguyên làm audit history. V2 không phải chứng nhận toàn bộ Gold RQ2 đã final; 12 resolved records ngoài sáu quyết định mới giữ nguyên và không tự gán HUMAN_APPROVED.

| Query | Units | Operation | Status | Human review |
|---|---:|---|---|---|
| Q004 | 5 | ENUMERATE | RESOLVED | v1 retained |
| Q007 | 7 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q008 | 4 | ENUMERATE | RESOLVED | HUMAN_APPROVED |
| Q020 | 1 | LOOKUP | RESOLVED | v1 retained |
| Q033 | 2 | PERCENT_CHANGE | RESOLVED | v1 retained |
| Q041 | 2 | DIFFERENCE | RESOLVED | v1 retained |
| Q046 | 2 | DIFFERENCE | RESOLVED | v1 retained |
| Q051 | null | DIFFERENCE | EXCLUDED_AMBIGUOUS_QUERY | HUMAN_APPROVED |
| Q058 | null | DIFFERENCE | EXCLUDED_AMBIGUOUS_QUERY | HUMAN_APPROVED |
| Q060 | 2 | COMPARE | RESOLVED | v1 retained |
| Q063 | 2 | COMPARE | RESOLVED | v1 retained |
| Q064 | 2 | DIFFERENCE | RESOLVED | v1 retained |
| Q070 | 6 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q071 | 2 | COMPARE | RESOLVED | v1 retained |
| Q074 | 5 | SYNTHESIZE | RESOLVED | v1 retained |
| Q082 | 5 | SYNTHESIZE | RESOLVED | v1 retained |
| Q084 | 5 | SYNTHESIZE | RESOLVED | HUMAN_APPROVED |
| Q089 | 5 | SYNTHESIZE | RESOLVED | v1 retained |

## Human decisions applied

- Q007: SYNTHESIS/SYNTHESIZE, RESOLVED, HUMAN_APPROVED; đúng 7 NUMERIC_FACT units cho năm bộ phận, loại trừ hợp nhất và tổng cộng tại 30/06/2025, triệu đồng. Multi-level header được human verified bằng PDF/page image trang 22 theo xác nhận của người dùng. Agent không tự xem ảnh PDF trong phiên finalization này.
- Q008: giữ đúng 4 conditions theo closed list (a)-(d). Quy tắc nhiều kỳ là substantive application rule nhưng ngoài boundary của query hỏi những điều kiện nào; không có unit thứ năm.
- Q070: giữ 6 dimensions; U3 general cost inclusion và U4 specific manufacturing composition riêng. Không chia U4 thành nguyên vật liệu/nhân công/sản xuất chung; kê khai thường xuyên được giữ vì có trong source.
- Q084: giữ 5 dimensions với cùng atomicity rule U3/U4; U4 giữ công suất bình thường. Không nhập kê khai thường xuyên từ Q070 hoặc ép số units giống nhau.
- Q051/Q058: HUMAN_APPROVED exclusion trước RQ2 experiment, không phải unresolved. required_evidence_units=null, rq2_eligibility=EXCLUDED, reason_code=AMBIGUOUS_QUERY_SEMANTICS. Null biểu thị chưa/không định nghĩa requirement cho RQ2, không phải tập rỗng sufficient.

## RQ2 exclusions

- Q051: The canonical query does not uniquely determine whether 'các khoản cho vay' refers to short-term loans, long-term loans, or their aggregate, and the original intended financial fact cannot be reliably recovered from available source artifacts.
- Q058: The canonical query does not uniquely determine whether 'cổ phiếu phổ thông' refers to issued/sold common shares or outstanding common shares. Equal numerical values do not resolve the intended financial fact.

Các exclusions được lưu riêng trong rq2_exclusions.jsonl; Q051/Q058 tiếp tục nằm nguyên vẹn trong RQ1. Không suy 'aggregate' là tổng ngắn/dài hạn hoặc dùng numerical equality để chốt financial fact.

## Human-approved guideline rules

1. Closed enumeration: Nếu source xác định closed list N conditions và query hỏi những điều kiện nào, mỗi substantive condition là một unit.
2. Narrative policy: Tách theo substantive policy dimensions, không theo số sentence hoặc clause.
3. General + specific rule: General principle và specific rule có thể là hai units riêng khi specific rule bổ sung thông tin không suy ra đầy đủ từ general rule và thiếu nó làm answer materially incomplete.
4. Calculation: Operands là evidence units; phép tính hoặc kết luận suy ra không phải unit riêng.
5. Ambiguous canonical semantics: Nếu intended financial fact không thể uniquely recover trước experiment, query có thể bị loại khỏi RQ2 nhưng phải giữ nguyên trong RQ1.

## Validation and preservation

PASS cho toàn bộ checklist dưới đây. RQ1 files chỉ được đọc bytes để hash, không parse ranking/metrics hoặc dùng kết quả method để quyết định annotation.

- PASS: canonical_87_unique_queries
- PASS: Q051_Q058_retained_in_RQ1
- PASS: same_18_B2A_queries_and_order
- PASS: query_text_unchanged
- PASS: other_12_records_unchanged
- PASS: exactly_two_exclusions
- PASS: exclusions_have_exact_human_reasons
- PASS: excluded_units_are_null_not_empty_lists
- PASS: human_approved_counts_7_4_6_5
- PASS: Q007_seven_numeric_facts
- PASS: Q007_PDF_check_closed
- PASS: preserved_Q008_Q070_Q084_unit_descriptions
- PASS: valid_resolved_unit_schema
- PASS: 16_resolved_2_excluded_0_unresolved
- PASS: RQ2_eligible_85
- PASS: no_pending_PDF_checks
- PASS: v1_summary_matches_v1_records
- PASS: canonical_hash_matches_B2A_v1_baseline
- PASS: canonical_queries_text_order_hash_unchanged
- PASS: RQ1_artifacts_and_Gold_unchanged
- PASS: B2A_v1_preserved
- PASS: no_retrieval_ranking_or_experiment_invoked
- PASS: no_method_outcome_used_for_Gold

SHA-256 canonical queries trước/sau: 970fc4405f4b3beff71736b2f2a8d0c8b6cb10133ef24382c44be9565010b9dc.

Đã kiểm tra 80 protected files; dữ liệu Gold, frozen pool/lock, kết quả RQ1, chunks và config giữ nguyên hash. Bốn artifacts v1 cũng giữ nguyên hash. Manifest v2 lưu toàn bộ hash trước/sau.

Không annotate B2B, không map candidate→unit, không tính coverage/sufficiency hoặc statistical tests, không chạy retrieval/ranking, không sửa RQ1.

B2A HUMAN-REVIEWED RESOLUTION COMPLETE
