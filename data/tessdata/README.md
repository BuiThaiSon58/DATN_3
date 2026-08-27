# Tesseract language data

OCR mặc định dùng `vie` và `eng`. Đặt các file chính thức sau trong thư mục này:

- `vie.traineddata`
- `eng.traineddata`
- `osd.traineddata` (autorotate)

Trong workspace hiện tại, hai model `tessdata_fast` đã được tải để chạy thử. Khi chuyển máy, có thể tải lại từ repository `tesseract-ocr/tessdata_fast`, rồi truyền:

```powershell
--tessdata-dir data\tessdata
```

Các file `.traineddata` là dependency runtime, không phải dữ liệu gold.
