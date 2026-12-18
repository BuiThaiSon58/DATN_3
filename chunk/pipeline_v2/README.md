# Geometry-complete chunking pipeline

Thư mục này giữ lệnh dựng benchmark RQ1c và kiểm thử của phiên bản có hình học.
Triển khai nằm trong [src/geometry](../../src/geometry) và dùng chung các module
OCR, phân tích văn bản và metadata từ `src/`.

## Khác biệt so với pipeline cũ

1. Trang có native text giữ word-level geometry từ PyMuPDF. Bbox được đổi từ
   PDF points sang render pixels tại cùng `ocr_dpi` đang dùng cho OCR.
2. Table detector dùng `source_words` cho cả native text và OCR.
3. Mỗi structured value lưu:
   - `source_bbox`;
   - `source_column_ordinal`;
   - raw temporal header và child-header bbox;
   - parent header và parent-header bbox nếu có.
4. Structured row có `localization_status=SOURCE_GEOMETRY_COMPLETE`; fallback
   của pdfplumber được đánh dấu `FALLBACK_NO_GEOMETRY` và không được dùng như
   một localization thành công.
5. Output benchmark nằm tại `chunk/benchmark/data/development/chunks/`. Runner kiểm tra source
   tree cũ, config, metadata, chunks và frozen pool/lock trước/sau chạy.
6. Ngày dùng dấu chấm như `30.9.2025` và lỗi text layer có cấu trúc đầy đủ như
   `30t09t2025` được chuẩn hóa sau khi kiểm tra lịch. Chuỗi không duy nhất như
   `01t0|2025` vẫn được giữ ở trạng thái chưa xác định.

## Chạy

```powershell
python chunk/pipeline_v2/run_pipeline_v2.py --split dev
python chunk/pipeline_v2/run_pipeline_v2.py --split test
python chunk/pipeline_v2/run_pipeline_v2.py --finalize
```

Runner tái sử dụng raw OCR cache của lượt chunking v1 khi cache key còn hợp lệ.
Không chạy BM25, SG-STR, Qwen hoặc Gold evaluation.

## Source gốc đã khóa

Tree SHA-256 của `src/chunking`, `src/parsing`, `src/schemas`, `src/utils` tại
thời điểm fork:

`e3afa262bcc2b501025a20da753d7ecd4a87c9cb814c17b86d5aba78cc5734fd`

Mọi thay đổi chức năng phải nằm trong fork này. Không đồng bộ ngược vào source
gốc nếu chưa có một quyết định migration riêng.
