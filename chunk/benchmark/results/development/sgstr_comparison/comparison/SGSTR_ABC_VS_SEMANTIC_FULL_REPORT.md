# SG-STR ABC vs Semantic - E2 regression va full SG-STR comparison

## A. Code changes

- Relative-period inference chi dung reporting period khi table scope va cap sibling CURRENT/PREVIOUS da duoc xac minh.
- Hai cot phai khac nhau, header paths day du va duration role tuong thich.
- Previous period duoc dich theo fiscal calendar; khong tru co dinh 365 ngay. Leap day duoc xu ly theo ngay cuoi thang Hai.
- Fiscal year khong bat dau 01/01 chi duoc xu ly khi `fiscal_year_start` co bang chung; neu thieu thi ABSTAIN.
- Atomic finalization, C7/C8, E1 va retrieval inputs khong thay doi.

## B. E2 regression

- **OBSERVED:** ABC va Semantic da chay inference doc lap tren cung 812 records, sau do moi mo Gold de evaluate.
- **OBSERVED:** 101/101 tests PASS.
- **OBSERVED:** Day la development/regression evaluation, khong phai held-out confirmation.

| Metric | ABC | Semantic | Delta |
|---|---:|---:|---:|
| Correct period sets | 717/812 | 737/812 | +20 |
| Period-set accuracy | 0.883005 | 0.907635 | +0.024630 |
| Corrected initial mismatches | 391/486 | 411/486 | +20 |
| Wrong RECONCILE | 4 | 0 | -4 |
| Incorrect KEEP_VERIFIED | 8 | 0 | -8 |
| False correction | 0 | 0 | 0 |
| Source mapping precision | 0.984814 | 1.000000 | +0.015186 |
| Value-mapping accuracy | 0.891843 | 0.913595 | +0.021752 |

Mau so: period-set accuracy = correct sets / records; issuance precision = correct issued sets / (KEEP + RECONCILE); issuance coverage = (KEEP + RECONCILE) / records; source-mapping precision = correct emitted value mappings / emitted value mappings. Cac gia tri issuance theo tung split nam trong `e2_metrics.csv`.

8 mandatory regression records va 18 relative recoveries nam trong `regression_cases.csv`. Semantic khong tai tao incorrect KEEP tren nhom bat buoc: 4 record chuyen sang ABSTAIN va 4 record duoc RECONCILE dung.

## C. Full SG-STR results

| Population / method | Records | E2 PASS | KEEP | RECONCILE | ABSTAIN | Correct sets | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dev / ABC | 232 | 206 | 206 | 0 | 26 | 232 | 1.000000 |
| Dev / Semantic | 232 | 215 | 215 | 0 | 17 | 232 | 1.000000 |
| Test / ABC | 580 | 438 | 43 | 395 | 142 | 485 | 0.836207 |
| Test / Semantic | 580 | 446 | 35 | 411 | 134 | 505 | 0.870690 |
| Combined / ABC | 812 | 644 | 249 | 395 | 168 | 717 | 0.883005 |
| Combined / Semantic | 812 | 661 | 250 | 411 | 151 | 737 | 0.907635 |

Source-grounded contract checks dat ABC 812/812 va Semantic 812/812. Tong hop duoc luu trong manifest; khong tao file audit trung gian rieng.

### Hard filtering va Soft reranking

- **NOT AVAILABLE:** The 812-record dev/test benchmark has no query_id/frozen Top-30 mapping, and its chunk_id intersection with the RQ1 frozen pool is empty.
- Benchmark co 0 query IDs; giao voi RQ1 frozen pool la 0 chunk IDs.
- Khong tao `filtering_metrics.csv`, `reranking_metrics.csv` hoac `per_query_deltas.csv` gia. Hard/Soft va MRR/nDCG chi co the chay sau khi co query-candidate mapping cung corpus.

## D. Case analysis

- 18 record `R100036-R100053`: ABC ABSTAIN -> Semantic RECONCILE dung. Ket qua chi chung minh mot cau truc comparative lap lai da quan sat.
- 8 mandatory false KEEP: Semantic chan 4 record bang ABSTAIN va sua dung 4 record bang RECONCILE.
- 18 mismatch van ABSTAIN voi `HEADER_CONTEXT_INCOMPLETE`; source trace chi tiet van nam trong inference artifacts.
- `decision_transitions.csv` chua transition va correctness o cap record. Co 22 record WRONG -> CORRECT, 788 record khong doi correctness, va 2 regression CORRECT -> WRONG (`R000446`, `R000447`) do Semantic chuyen ABC RECONCILE dung sang ABSTAIN.

## E. Limitations

- Gold/PDF dev/test da duoc dung de chan doan va phat trien resolver.
- 18 relative recoveries tap trung trong mot mau bang AAM, chua chung minh kha nang tong quat hoa.
- OCR, multiline parent header va source scope van gay ABSTAIN; C7/C8 khong duoc noi long.
- Khong co query-level population cho 812 records, nen chua the ket luan Hard retention, MRR, nDCG hay Soft reranking.
