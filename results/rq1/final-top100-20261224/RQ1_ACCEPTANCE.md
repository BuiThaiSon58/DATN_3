# Nghiệm thu RQ1 trên frozen BM25 Top 100

Bốn quyết định Q007=0, Q008=0, Q030=1 và Q051=1 đã được người dùng phê duyệt bằng tin nhắn approve. Hồ sơ đầy đủ tại data/gold/rq1/final_top100/adjudication_log.jsonl. Q007 giữ 0 vì đoạn chỉ cung cấp cấu trúc nhóm và đơn vị, thiếu dòng tài sản bộ phận. Rà các cặp liên quan không tìm thấy tiền lệ tương đương chỉ có tiêu đề.

Gold FROZEN. 87 câu, 8.700 cặp, 119 relevant, 8.581 non-relevant, 0 chưa phân xử. 8.696 bản ghi cũ giữ nguyên. Population, checksum và kiểm tra bắt buộc nằm trong manifest của release.

Population 87 câu, 75 có ít nhất một đoạn liên quan và 12 không có đoạn liên quan trong pool. Phân bố số đoạn liên quan theo câu: {'1': 40, '2': 30, '0': 12, '4': 2, '5': 1, '3': 2}.

Candidate-generation misses theo nhãn trong pool: Q003, Q007, Q026, Q035, Q043, Q054, Q065, Q066, Q072, Q075, Q076, Q086. Đây là số câu không có bằng chứng liên quan đã gán nhãn trong pool, chưa xác định khả năng tồn tại bằng chứng ngoài pool.

## Kết quả theo k

### all_queries (87 câu)

| Method | k | Hit | Recall | nDCG | MRR |
|---|---:|---:|---:|---:|---:|
| bm25 | 1 | 35.6322% | 21.5900% | 35.6322% | 35.6322% |
| bm25 | 5 | 52.8736% | 42.2797% | 35.8740% | 41.0728% |
| bm25 | 10 | 58.6207% | 51.4751% | 38.8884% | 41.6858% |
| bm25 | 20 | 67.8161% | 61.7050% | 41.8452% | 42.3096% |
| bm25 | 30 | 74.7126% | 70.1341% | 43.9056% | 42.5990% |
| hard_off | 1 | 42.5287% | 27.1456% | 42.5287% | 42.5287% |
| hard_off | 5 | 52.8736% | 37.9119% | 37.0518% | 45.9579% |
| hard_off | 10 | 52.8736% | 38.7739% | 37.4154% | 45.9579% |
| hard_off | 20 | 52.8736% | 39.3487% | 37.6058% | 45.9579% |
| hard_off | 30 | 52.8736% | 39.3487% | 37.6058% | 45.9579% |
| hard_on | 1 | 48.2759% | 32.3180% | 48.2759% | 48.2759% |
| hard_on | 5 | 59.7701% | 45.1341% | 43.6530% | 52.2797% |
| hard_on | 10 | 59.7701% | 46.2261% | 44.1396% | 52.2797% |
| hard_on | 20 | 59.7701% | 46.8008% | 44.3300% | 52.2797% |
| hard_on | 30 | 59.7701% | 46.8008% | 44.3300% | 52.2797% |
| soft_off | 1 | 48.2759% | 31.1686% | 48.2759% | 48.2759% |
| soft_off | 5 | 71.2644% | 61.8008% | 53.5919% | 57.3180% |
| soft_off | 10 | 78.1609% | 73.3333% | 57.9160% | 58.2243% |
| soft_off | 20 | 85.0575% | 81.9540% | 60.3809% | 58.7315% |
| soft_off | 30 | 85.0575% | 83.6207% | 60.8575% | 58.7315% |
| soft_on | 1 | 48.2759% | 31.1686% | 48.2759% | 48.2759% |
| soft_on | 5 | 72.4138% | 63.3333% | 54.3193% | 57.6054% |
| soft_on | 10 | 78.1609% | 73.1034% | 57.9554% | 58.3475% |
| soft_on | 20 | 85.0575% | 82.1839% | 60.6128% | 58.8546% |
| soft_on | 30 | 85.0575% | 83.6207% | 61.0092% | 58.8546% |

| Cặp | k | Metric | Delta (điểm %) | Tăng | Không đổi | Giảm |
|---|---:|---|---:|---:|---:|---:|
| hard ON – OFF | 1 | known_hit | 5.7471 | 5 | 82 | 0 |
| hard ON – OFF | 1 | known_recall | 5.1724 | 5 | 82 | 0 |
| hard ON – OFF | 1 | known_ndcg | 5.7471 | 5 | 82 | 0 |
| hard ON – OFF | 1 | known_rr | 5.7471 | 5 | 82 | 0 |
| hard ON – OFF | 5 | known_hit | 6.8966 | 6 | 81 | 0 |
| hard ON – OFF | 5 | known_recall | 7.2222 | 9 | 78 | 0 |
| hard ON – OFF | 5 | known_ndcg | 6.6012 | 9 | 78 | 0 |
| hard ON – OFF | 5 | known_rr | 6.3218 | 6 | 81 | 0 |
| hard ON – OFF | 10 | known_hit | 6.8966 | 6 | 81 | 0 |
| hard ON – OFF | 10 | known_recall | 7.4521 | 9 | 78 | 0 |
| hard ON – OFF | 10 | known_ndcg | 6.7242 | 9 | 78 | 0 |
| hard ON – OFF | 10 | known_rr | 6.3218 | 6 | 81 | 0 |
| hard ON – OFF | 20 | known_hit | 6.8966 | 6 | 81 | 0 |
| hard ON – OFF | 20 | known_recall | 7.4521 | 9 | 78 | 0 |
| hard ON – OFF | 20 | known_ndcg | 6.7242 | 9 | 78 | 0 |
| hard ON – OFF | 20 | known_rr | 6.3218 | 6 | 81 | 0 |
| hard ON – OFF | 30 | known_hit | 6.8966 | 6 | 81 | 0 |
| hard ON – OFF | 30 | known_recall | 7.4521 | 9 | 78 | 0 |
| hard ON – OFF | 30 | known_ndcg | 6.7242 | 9 | 78 | 0 |
| hard ON – OFF | 30 | known_rr | 6.3218 | 6 | 81 | 0 |
| soft ON – OFF | 1 | known_hit | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 1 | known_recall | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 1 | known_ndcg | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 1 | known_rr | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 5 | known_hit | 1.1494 | 1 | 86 | 0 |
| soft ON – OFF | 5 | known_recall | 1.5326 | 2 | 85 | 0 |
| soft ON – OFF | 5 | known_ndcg | 0.7273 | 2 | 85 | 0 |
| soft ON – OFF | 5 | known_rr | 0.2874 | 1 | 86 | 0 |
| soft ON – OFF | 10 | known_hit | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 10 | known_recall | -0.2299 | 0 | 86 | 1 |
| soft ON – OFF | 10 | known_ndcg | 0.0394 | 2 | 84 | 1 |
| soft ON – OFF | 10 | known_rr | 0.1232 | 1 | 86 | 0 |
| soft ON – OFF | 20 | known_hit | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 20 | known_recall | 0.2299 | 1 | 86 | 0 |
| soft ON – OFF | 20 | known_ndcg | 0.2320 | 3 | 84 | 0 |
| soft ON – OFF | 20 | known_rr | 0.1232 | 1 | 86 | 0 |
| soft ON – OFF | 30 | known_hit | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 30 | known_recall | 0.0000 | 0 | 87 | 0 |
| soft ON – OFF | 30 | known_ndcg | 0.1517 | 2 | 84 | 1 |
| soft ON – OFF | 30 | known_rr | 0.1232 | 1 | 86 | 0 |

### candidate_conditional (75 câu)

| Method | k | Hit | Recall | nDCG | MRR |
|---|---:|---:|---:|---:|---:|
| bm25 | 1 | 41.3333% | 25.0444% | 41.3333% | 41.3333% |
| bm25 | 5 | 61.3333% | 49.0444% | 41.6139% | 47.6444% |
| bm25 | 10 | 68.0000% | 59.7111% | 45.1105% | 48.3556% |
| bm25 | 20 | 78.6667% | 71.5778% | 48.5404% | 49.0791% |
| bm25 | 30 | 86.6667% | 81.3556% | 50.9305% | 49.4149% |
| hard_off | 1 | 49.3333% | 31.4889% | 49.3333% | 49.3333% |
| hard_off | 5 | 61.3333% | 43.9778% | 42.9801% | 53.3111% |
| hard_off | 10 | 61.3333% | 44.9778% | 43.4018% | 53.3111% |
| hard_off | 20 | 61.3333% | 45.6444% | 43.6228% | 53.3111% |
| hard_off | 30 | 61.3333% | 45.6444% | 43.6228% | 53.3111% |
| hard_on | 1 | 56.0000% | 37.4889% | 56.0000% | 56.0000% |
| hard_on | 5 | 69.3333% | 52.3556% | 50.6375% | 60.6444% |
| hard_on | 10 | 69.3333% | 53.6222% | 51.2019% | 60.6444% |
| hard_on | 20 | 69.3333% | 54.2889% | 51.4228% | 60.6444% |
| hard_on | 30 | 69.3333% | 54.2889% | 51.4228% | 60.6444% |
| soft_off | 1 | 56.0000% | 36.1556% | 56.0000% | 56.0000% |
| soft_off | 5 | 82.6667% | 71.6889% | 62.1666% | 66.4889% |
| soft_off | 10 | 90.6667% | 85.0667% | 67.1825% | 67.5402% |
| soft_off | 20 | 98.6667% | 95.0667% | 70.0418% | 68.1285% |
| soft_off | 30 | 98.6667% | 97.0000% | 70.5947% | 68.1285% |
| soft_on | 1 | 56.0000% | 36.1556% | 56.0000% | 56.0000% |
| soft_on | 5 | 84.0000% | 73.4667% | 63.0104% | 66.8222% |
| soft_on | 10 | 90.6667% | 84.8000% | 67.2282% | 67.6831% |
| soft_on | 20 | 98.6667% | 95.3333% | 70.3109% | 68.2714% |
| soft_on | 30 | 98.6667% | 97.0000% | 70.7707% | 68.2714% |

| Cặp | k | Metric | Delta (điểm %) | Tăng | Không đổi | Giảm |
|---|---:|---|---:|---:|---:|---:|
| hard ON – OFF | 1 | known_hit | 6.6667 | 5 | 70 | 0 |
| hard ON – OFF | 1 | known_recall | 6.0000 | 5 | 70 | 0 |
| hard ON – OFF | 1 | known_ndcg | 6.6667 | 5 | 70 | 0 |
| hard ON – OFF | 1 | known_rr | 6.6667 | 5 | 70 | 0 |
| hard ON – OFF | 5 | known_hit | 8.0000 | 6 | 69 | 0 |
| hard ON – OFF | 5 | known_recall | 8.3778 | 9 | 66 | 0 |
| hard ON – OFF | 5 | known_ndcg | 7.6574 | 9 | 66 | 0 |
| hard ON – OFF | 5 | known_rr | 7.3333 | 6 | 69 | 0 |
| hard ON – OFF | 10 | known_hit | 8.0000 | 6 | 69 | 0 |
| hard ON – OFF | 10 | known_recall | 8.6444 | 9 | 66 | 0 |
| hard ON – OFF | 10 | known_ndcg | 7.8000 | 9 | 66 | 0 |
| hard ON – OFF | 10 | known_rr | 7.3333 | 6 | 69 | 0 |
| hard ON – OFF | 20 | known_hit | 8.0000 | 6 | 69 | 0 |
| hard ON – OFF | 20 | known_recall | 8.6444 | 9 | 66 | 0 |
| hard ON – OFF | 20 | known_ndcg | 7.8000 | 9 | 66 | 0 |
| hard ON – OFF | 20 | known_rr | 7.3333 | 6 | 69 | 0 |
| hard ON – OFF | 30 | known_hit | 8.0000 | 6 | 69 | 0 |
| hard ON – OFF | 30 | known_recall | 8.6444 | 9 | 66 | 0 |
| hard ON – OFF | 30 | known_ndcg | 7.8000 | 9 | 66 | 0 |
| hard ON – OFF | 30 | known_rr | 7.3333 | 6 | 69 | 0 |
| soft ON – OFF | 1 | known_hit | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 1 | known_recall | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 1 | known_ndcg | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 1 | known_rr | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 5 | known_hit | 1.3333 | 1 | 74 | 0 |
| soft ON – OFF | 5 | known_recall | 1.7778 | 2 | 73 | 0 |
| soft ON – OFF | 5 | known_ndcg | 0.8437 | 2 | 73 | 0 |
| soft ON – OFF | 5 | known_rr | 0.3333 | 1 | 74 | 0 |
| soft ON – OFF | 10 | known_hit | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 10 | known_recall | -0.2667 | 0 | 74 | 1 |
| soft ON – OFF | 10 | known_ndcg | 0.0457 | 2 | 72 | 1 |
| soft ON – OFF | 10 | known_rr | 0.1429 | 1 | 74 | 0 |
| soft ON – OFF | 20 | known_hit | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 20 | known_recall | 0.2667 | 1 | 74 | 0 |
| soft ON – OFF | 20 | known_ndcg | 0.2691 | 3 | 72 | 0 |
| soft ON – OFF | 20 | known_rr | 0.1429 | 1 | 74 | 0 |
| soft ON – OFF | 30 | known_hit | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 30 | known_recall | 0.0000 | 0 | 75 | 0 |
| soft ON – OFF | 30 | known_ndcg | 0.1760 | 2 | 72 | 1 |
| soft ON – OFF | 30 | known_rr | 0.1429 | 1 | 74 | 0 |

## Đối chiếu kết quả chẩn đoán cũ

| Method | k | Metric | Cũ | Mới | Delta (điểm %) |
|---|---:|---|---:|---:|---:|
| bm25 | 1 | known_hit | 35.6322% | 35.6322% | 0.0000 |
| bm25 | 1 | known_recall | 21.5900% | 21.5900% | 0.0000 |
| bm25 | 1 | known_ndcg | 35.6322% | 35.6322% | 0.0000 |
| bm25 | 1 | known_rr | 35.6322% | 35.6322% | 0.0000 |
| bm25 | 5 | known_hit | 52.8736% | 52.8736% | 0.0000 |
| bm25 | 5 | known_recall | 42.2797% | 42.2797% | 0.0000 |
| bm25 | 5 | known_ndcg | 35.8740% | 35.8740% | 0.0000 |
| bm25 | 5 | known_rr | 41.0728% | 41.0728% | 0.0000 |
| bm25 | 10 | known_hit | 58.6207% | 58.6207% | 0.0000 |
| bm25 | 10 | known_recall | 51.4751% | 51.4751% | 0.0000 |
| bm25 | 10 | known_ndcg | 38.8884% | 38.8884% | 0.0000 |
| bm25 | 10 | known_rr | 41.6858% | 41.6858% | 0.0000 |
| bm25 | 20 | known_hit | 67.8161% | 67.8161% | 0.0000 |
| bm25 | 20 | known_recall | 61.8008% | 61.7050% | -0.0958 |
| bm25 | 20 | known_ndcg | 41.8678% | 41.8452% | -0.0227 |
| bm25 | 20 | known_rr | 42.3096% | 42.3096% | 0.0000 |
| bm25 | 30 | known_hit | 74.7126% | 74.7126% | 0.0000 |
| bm25 | 30 | known_recall | 70.3257% | 70.1341% | -0.1916 |
| bm25 | 30 | known_ndcg | 43.9481% | 43.9056% | -0.0425 |
| bm25 | 30 | known_rr | 42.5990% | 42.5990% | 0.0000 |
| hard_off | 1 | known_hit | 42.5287% | 42.5287% | 0.0000 |
| hard_off | 1 | known_recall | 27.1456% | 27.1456% | 0.0000 |
| hard_off | 1 | known_ndcg | 42.5287% | 42.5287% | 0.0000 |
| hard_off | 1 | known_rr | 42.5287% | 42.5287% | 0.0000 |
| hard_off | 5 | known_hit | 52.8736% | 52.8736% | 0.0000 |
| hard_off | 5 | known_recall | 38.0077% | 37.9119% | -0.0958 |
| hard_off | 5 | known_ndcg | 37.0909% | 37.0518% | -0.0391 |
| hard_off | 5 | known_rr | 45.9579% | 45.9579% | 0.0000 |
| hard_off | 10 | known_hit | 52.8736% | 52.8736% | 0.0000 |
| hard_off | 10 | known_recall | 38.5824% | 38.7739% | 0.1916 |
| hard_off | 10 | known_ndcg | 37.2946% | 37.4154% | 0.1208 |
| hard_off | 10 | known_rr | 45.9579% | 45.9579% | 0.0000 |
| hard_off | 20 | known_hit | 52.8736% | 52.8736% | 0.0000 |
| hard_off | 20 | known_recall | 39.1571% | 39.3487% | 0.1916 |
| hard_off | 20 | known_ndcg | 37.4851% | 37.6058% | 0.1208 |
| hard_off | 20 | known_rr | 45.9579% | 45.9579% | 0.0000 |
| hard_off | 30 | known_hit | 52.8736% | 52.8736% | 0.0000 |
| hard_off | 30 | known_recall | 39.1571% | 39.3487% | 0.1916 |
| hard_off | 30 | known_ndcg | 37.4851% | 37.6058% | 0.1208 |
| hard_off | 30 | known_rr | 45.9579% | 45.9579% | 0.0000 |
| hard_on | 1 | known_hit | 48.2759% | 48.2759% | 0.0000 |
| hard_on | 1 | known_recall | 32.3180% | 32.3180% | 0.0000 |
| hard_on | 1 | known_ndcg | 48.2759% | 48.2759% | 0.0000 |
| hard_on | 1 | known_rr | 48.2759% | 48.2759% | 0.0000 |
| hard_on | 5 | known_hit | 59.7701% | 59.7701% | 0.0000 |
| hard_on | 5 | known_recall | 45.2299% | 45.1341% | -0.0958 |
| hard_on | 5 | known_ndcg | 43.6921% | 43.6530% | -0.0391 |
| hard_on | 5 | known_rr | 52.2797% | 52.2797% | 0.0000 |
| hard_on | 10 | known_hit | 59.7701% | 59.7701% | 0.0000 |
| hard_on | 10 | known_recall | 46.0345% | 46.2261% | 0.1916 |
| hard_on | 10 | known_ndcg | 44.0188% | 44.1396% | 0.1208 |
| hard_on | 10 | known_rr | 52.2797% | 52.2797% | 0.0000 |
| hard_on | 20 | known_hit | 59.7701% | 59.7701% | 0.0000 |
| hard_on | 20 | known_recall | 46.6092% | 46.8008% | 0.1916 |
| hard_on | 20 | known_ndcg | 44.2092% | 44.3300% | 0.1208 |
| hard_on | 20 | known_rr | 52.2797% | 52.2797% | 0.0000 |
| hard_on | 30 | known_hit | 59.7701% | 59.7701% | 0.0000 |
| hard_on | 30 | known_recall | 46.6092% | 46.8008% | 0.1916 |
| hard_on | 30 | known_ndcg | 44.2092% | 44.3300% | 0.1208 |
| hard_on | 30 | known_rr | 52.2797% | 52.2797% | 0.0000 |
| soft_off | 1 | known_hit | 48.2759% | 48.2759% | 0.0000 |
| soft_off | 1 | known_recall | 31.1686% | 31.1686% | 0.0000 |
| soft_off | 1 | known_ndcg | 48.2759% | 48.2759% | 0.0000 |
| soft_off | 1 | known_rr | 48.2759% | 48.2759% | 0.0000 |
| soft_off | 5 | known_hit | 71.2644% | 71.2644% | 0.0000 |
| soft_off | 5 | known_recall | 61.8966% | 61.8008% | -0.0958 |
| soft_off | 5 | known_ndcg | 53.6310% | 53.5919% | -0.0391 |
| soft_off | 5 | known_rr | 57.3180% | 57.3180% | 0.0000 |
| soft_off | 10 | known_hit | 77.0115% | 78.1609% | 1.1494 |
| soft_off | 10 | known_recall | 72.2797% | 73.3333% | 1.0536 |
| soft_off | 10 | known_ndcg | 57.5924% | 57.9160% | 0.3235 |
| soft_off | 10 | known_rr | 58.0806% | 58.2243% | 0.1437 |
| soft_off | 20 | known_hit | 83.9080% | 85.0575% | 1.1494 |
| soft_off | 20 | known_recall | 80.7088% | 81.9540% | 1.2452 |
| soft_off | 20 | known_ndcg | 59.9567% | 60.3809% | 0.4242 |
| soft_off | 20 | known_rr | 58.5878% | 58.7315% | 0.1437 |
| soft_off | 30 | known_hit | 83.9080% | 85.0575% | 1.1494 |
| soft_off | 30 | known_recall | 82.3755% | 83.6207% | 1.2452 |
| soft_off | 30 | known_ndcg | 60.4333% | 60.8575% | 0.4242 |
| soft_off | 30 | known_rr | 58.5878% | 58.7315% | 0.1437 |
| soft_on | 1 | known_hit | 48.2759% | 48.2759% | 0.0000 |
| soft_on | 1 | known_recall | 31.1686% | 31.1686% | 0.0000 |
| soft_on | 1 | known_ndcg | 48.2759% | 48.2759% | 0.0000 |
| soft_on | 1 | known_rr | 48.2759% | 48.2759% | 0.0000 |
| soft_on | 5 | known_hit | 72.4138% | 72.4138% | 0.0000 |
| soft_on | 5 | known_recall | 63.4291% | 63.3333% | -0.0958 |
| soft_on | 5 | known_ndcg | 54.3583% | 54.3193% | -0.0391 |
| soft_on | 5 | known_rr | 57.6054% | 57.6054% | 0.0000 |
| soft_on | 10 | known_hit | 77.0115% | 78.1609% | 1.1494 |
| soft_on | 10 | known_recall | 72.0498% | 73.1034% | 1.0536 |
| soft_on | 10 | known_ndcg | 57.6318% | 57.9554% | 0.3235 |
| soft_on | 10 | known_rr | 58.2038% | 58.3475% | 0.1437 |
| soft_on | 20 | known_hit | 83.9080% | 85.0575% | 1.1494 |
| soft_on | 20 | known_recall | 80.9387% | 82.1839% | 1.2452 |
| soft_on | 20 | known_ndcg | 60.1886% | 60.6128% | 0.4242 |
| soft_on | 20 | known_rr | 58.7110% | 58.8546% | 0.1437 |
| soft_on | 30 | known_hit | 83.9080% | 85.0575% | 1.1494 |
| soft_on | 30 | known_recall | 82.3755% | 83.6207% | 1.2452 |
| soft_on | 30 | known_ndcg | 60.5850% | 61.0092% | 0.4242 |
| soft_on | 30 | known_rr | 58.7110% | 58.8546% | 0.1437 |

## Nội dung báo cáo cần đồng bộ

Tóm tắt, Abstract, mục 4.3.2–4.3.3, mục 5.2, Bảng 5.10, mục 5.5, kết luận và hạn chế Chương 6. Bổ sung population 75/87 và 12 câu không có bằng chứng trong pool. Cập nhật biểu đồ RQ1 nếu có và phụ lục tái lập.

Giới hạn: nhãn trong Top 100; kết quả không định lượng độ liên quan ngoài pool. RQ2 vẫn có trạng thái đánh giá riêng. Bản Gold lịch sử và cấu hình cũ còn tại đường dẫn gốc; lệnh chính thức sử dụng release mới qua experiments.rq1.evaluate_frozen.
