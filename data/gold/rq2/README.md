# Gold RQ2

Bộ Gold đã khóa gồm 81 câu, 155 unit và 6.482 cặp trong phạm vi C ∪ X. Có 131 nhóm bằng chứng và 17 ánh xạ kỳ đủ điều kiện. Một ánh xạ kỳ bị loại vẫn có quyết định để truy vết.

| Tệp | Nội dung |
|---|---|
| [Hướng dẫn](rules/annotation_guideline.md) | Quy tắc gán nhãn và xác lập bằng chứng |
| [Yêu cầu bằng chứng](query_requirements.jsonl) | Câu hỏi và các unit. Danh sách loại trừ nằm trong rq2_exclusions.jsonl |
| [Nhãn từng cặp](pair_labels.jsonl) | FULL, PARTIAL, NONE và căn cứ phê duyệt |
| [Gold theo unit](unit_support.jsonl) | Các nhóm tối thiểu được evaluator dùng |
| [Nhóm bằng chứng](support_groups.jsonl) | Loại nhóm, ứng dụng suy luận và tham chiếu phê duyệt |
| [Ánh xạ kỳ](temporal_source.jsonl) | Hồ sơ nguồn và chỉ số ô |
| [Quyết định](approvals.jsonl) | Hồ sơ phê duyệt các cặp, nhóm, unit và quy tắc. Quyết định về kỳ nằm trong temporal_approvals.jsonl |
| [Manifest](manifest.json) | Trạng thái khóa và SHA-256 của các tệp phát hành |

Manifest giữ mã phiên bản định dạng kỹ thuật để evaluator chọn đúng schema. Các nhãn, nhóm và ánh xạ kỳ giữ đúng quyết định của bản đã khóa.
