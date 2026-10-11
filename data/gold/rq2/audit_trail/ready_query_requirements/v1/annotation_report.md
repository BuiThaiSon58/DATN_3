# RQ2 READY-query required evidence units — draft v1

AI_ASSISTED_DRAFT, chưa phải final Gold. Query→requirements only; không tạo candidate→unit support labels, không merge full Gold hoặc chạy sufficiency/ranking/evaluation.

Population: đúng 69 READY IDs từ semantic audit; không overlap 18 frozen difficult IDs hoặc Q051/Q058. 64 drafted, 5 NEEDS_ESCALATION; các escalations chưa bị exclude khỏi RQ2.

Tổng 96 units chỉ cho các query đã draft; 93 numeric và 3 narrative. 32 single-unit, 32 multi-unit. Không tính null requirements là zero-unit sufficient.

## Query-type distribution

| Type | Count |
|---|---:|
| COMPARISON | 15 |
| DERIVED | 22 |
| SINGLE_FACT | 32 |

## Per-query review

| Query | Units | Operation | Annotation status | Priority |
|---|---:|---|---|---|
| Q001 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q002 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q003 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q005 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q006 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q009 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q010 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q011 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q012 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q013 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q014 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q015 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q016 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q017 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q018 | 1 | LOOKUP | AI_ASSISTED_DRAFT | MEDIUM |
| Q019 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q021 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q022 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q025 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q026 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | MEDIUM |
| Q027 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q028 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q029 | 2 | RATIO | AI_ASSISTED_DRAFT | MEDIUM |
| Q030 | 2 | COMPARE | AI_ASSISTED_DRAFT | HIGH |
| Q031 | null | COMPARE | NEEDS_ESCALATION | HIGH |
| Q032 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q034 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q035 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | MEDIUM |
| Q036 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q037 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | HIGH |
| Q038 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q039 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q040 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q042 | 2 | COMPARE | AI_ASSISTED_DRAFT | HIGH |
| Q043 | 2 | RATIO | AI_ASSISTED_DRAFT | MEDIUM |
| Q044 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q045 | 2 | RATIO | AI_ASSISTED_DRAFT | MEDIUM |
| Q047 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q048 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q049 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q050 | null | PERCENT_CHANGE | NEEDS_ESCALATION | HIGH |
| Q052 | 1 | LOOKUP | AI_ASSISTED_DRAFT | LOW |
| Q053 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | MEDIUM |
| Q054 | 2 | RATIO | AI_ASSISTED_DRAFT | HIGH |
| Q055 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q056 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q057 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | HIGH |
| Q059 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q061 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q062 | null | PERCENT_CHANGE | NEEDS_ESCALATION | HIGH |
| Q065 | null | RATIO | NEEDS_ESCALATION | HIGH |
| Q066 | 2 | COMPARE | AI_ASSISTED_DRAFT | HIGH |
| Q067 | 2 | RATIO | AI_ASSISTED_DRAFT | MEDIUM |
| Q068 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | MEDIUM |
| Q069 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q072 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q073 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q075 | 2 | COMPARE | AI_ASSISTED_DRAFT | HIGH |
| Q076 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | MEDIUM |
| Q077 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q078 | 2 | COMPARE | AI_ASSISTED_DRAFT | HIGH |
| Q079 | 1 | LOOKUP | AI_ASSISTED_DRAFT | MEDIUM |
| Q080 | 2 | COMPARE | AI_ASSISTED_DRAFT | MEDIUM |
| Q081 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q083 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |
| Q085 | null | COMPARE | NEEDS_ESCALATION | HIGH |
| Q086 | 2 | DIFFERENCE | AI_ASSISTED_DRAFT | MEDIUM |
| Q087 | 2 | PERCENT_CHANGE | AI_ASSISTED_DRAFT | HIGH |
| Q088 | 1 | LOOKUP | AI_ASSISTED_DRAFT | HIGH |

## NEEDS_ESCALATION

- Q031 (FINANCIAL_ROLE_UNCLEAR): Mục 8 có 'Phải thu khác' riêng dưới ngắn hạn và dài hạn, ngoài ra có các subtotals. Query không xác định dòng/kỳ hạn hoặc tổng; Gold locator ngắn hạn không chứng minh intended financial fact. Cần: Human xác nhận cần dòng phải thu khác ngắn hạn, dài hạn hay tổng/phạm vi khác; không tự chọn hoặc cộng các dòng.
- Q050 (AMBIGUOUS_QUERY_SEMANTICS): Có 'Các khoản cho vay' ở cả phần ngắn hạn và dài hạn. Query không xác định kỳ hạn hoặc tổng. Không hiểu Gold locator của short-term row là chỉ dẫn intended financial fact; vấn đề phạm vi tương tự frozen exclusion Q051. Cần: Human chốt short-term, long-term hay aggregate intended loans; nếu không phục hồi được nghĩa thì human quyết định resolve/exclude. Query chưa bị loại trong draft này.
- Q062 (FINANCIAL_ROLE_UNCLEAR): Mục 16 có dòng dự phòng bảo hành sản phẩm, hàng hóa ở cả dự phòng ngắn hạn và dài hạn, với hai bộ balances khác nhau. Query không nêu kỳ hạn hoặc tổng; không tự dùng short-term Gold row. Cần: Human xác nhận financial role ngắn hạn, dài hạn hay tổng dự phòng bảo hành trước khi định nghĩa hai operands.
- Q065 (PDF_LAYOUT_REQUIRED): Trang báo cáo kết quả kinh doanh tách khối labels/codes khỏi khối số liệu; không có structured table row cho net sales/PAT trong corpus page này. Cột quý/sáu tháng có header nhưng row-to-cell alignment dựa vào thứ tự OCR chưa được xác minh; không đoán mapping từ khối số liệu. Cần: Ảnh/PDF trang vật lý 6, xác minh dòng doanh thu thuần mã 10 và PAT toàn Tập đoàn mã 60, cột Quý II/2026, VND. Margin cần hai operands, không thêm ratio result.
- Q085 (FINANCIAL_ROLE_UNCLEAR): Công cụ và dụng cụ là một dòng chi phí chờ phân bổ ngắn hạn ở 11(a), đồng thời là một cột roll-forward dài hạn ở 11(b). Query chỉ nêu metric và hai ngày, không chốt ngắn hạn/dài hạn/tổng; cùng label không đồng nghĩa cùng financial fact. Cần: Human xác nhận requirement về công cụ/dụng cụ là ngắn hạn, dài hạn hay tổng; nếu chọn dài hạn cần chốt opening/closing balances thay vì các flow tăng/phân bổ.

## HIGH-priority human review

Q001, Q005, Q017, Q019, Q030, Q031, Q036, Q037, Q039, Q042, Q050, Q054, Q057, Q059, Q062, Q065, Q066, Q073, Q075, Q077, Q078, Q081, Q083, Q085, Q087, Q088

Priority counts (toàn bộ 69): LOW=18, MEDIUM=25, HIGH=26.

## Source-boundary and role decisions

- Bốn query inventory trên báo cáo tình hình tài chính dùng reported carrying amount, tổng hợp mã 140; phân biệt giá gốc/provision và không dựa vào numerical equality để chọn role. Các trường hợp này được HIGH priority.
- Q031/Q050/Q062/Q085 phát hiện duplicate financial labels ở ngắn/dài hạn dù audit READY; Gold relevance locator không quyết định intended role. Giữ null requirements để human chốt.
- Q072/Q086/Q087: thuê hoạt động/quảng cáo được trình bày riêng ở phần ngắn hạn; đã kiểm tra section dài hạn lân cận và không tự nhập chi phí đất/khác vào metric được hỏi.
- Quarter/half-year flows phục hồi temporal meaning từ header của báo cáo, không coi date-only/year-only parsed headers là stocks hoặc full-year flows.
- Q073/Q081/Q088: một NARRATIVE_ASSERTION về nội dung kết luận; giữ SINGLE_FACT/LOOKUP từ audit. Không copy năm units scope+conclusion từ frozen examples khi query chỉ hỏi conclusion.
- Q017: total/gross revenue trong thuyết minh, không net sales. OCR số ở dòng tổng khác cách ghi gross revenue tại trang báo cáo; requirement identity không đổi, nhưng cần review giá trị trước khi lập answer key.
- Q018: thuyết minh nêu PAT toàn Tập đoàn theo tỷ đồng; giữ measurement context của đoạn source, không phát minh requirement về extra numerical precision.
- Q030: OCR số current closing cash thiếu digits, nhưng financial role/date association rõ; không khôi phục hoặc claim verified numerical answer. HIGH priority.
- Q083: label OCR nhiễu nhưng section/continuation xác định financing subtotal flow; HIGH priority để kiểm tra lại basis.

## Operation changes from audit

Không có operation changes; tất cả records ghi operation_changed_from_audit=false. Unit type có thể là narrative dù operation LOOKUP.

## PDF requests

- Q065: HPG_Baocaotaichinh_Q2_2026_Hopnhat.pdf, trang vật lý 6. Xác minh header/cell alignment của net sales mã 10 và PAT toàn Tập đoàn mã 60, cột Quý II/2026, VND.

## Guideline and validation

Áp dụng sáu human-approved rules trong frozen manifest. Units là facts/operands hoặc substantive assertions; không có standalone provenance fields, derived results hoặc candidate support labels. Đây là semantic source review bởi AI, không phải independent human approval.

- PASS: exact_69_ready_unique_IDs_in_order
- PASS: no_excluded_Q051_Q058
- PASS: no_overlap_with_frozen_difficult_queries
- PASS: canonical_text_preserved
- PASS: audit_query_text_matches_canonical
- PASS: all_operations_from_allowed_taxonomy
- PASS: valid_record_schema_units_sources_and_operations
- PASS: escalation_file_exactly_matches_escalated_records
- PASS: authorized_inputs_unchanged
- PASS: canonical_RQ1_87_queries
- PASS: canonical_hash_matches_frozen_B2A_baseline
- PASS: frozen_guideline_has_six_human_approved_rules
- PASS: frozen_artifacts_and_exclusions_unchanged
- PASS: no_ranking_outcome_used
- PASS: no_retrieval_ranking_metrics_or_experiment_run

Cả tám authorized input files giữ nguyên SHA-256. Canonical RQ1 vẫn 87 queries. Frozen difficult requirements và authoritative exclusions không sửa. Không đọc method outcomes; không gọi retrieval, ranking, metrics hoặc experiment.

RQ2 READY-QUERY REQUIREMENT ANNOTATION READY FOR HUMAN REVIEW
