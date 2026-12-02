from collections import Counter
import hashlib
import json
from pathlib import Path


out = Path(__file__).resolve().parent
project = out.parents[2]
study = out.parent
phase3 = study / 'phase_3_20261128'
gold_file = study / 'gold_opening_date_review_20261128/value_period_gold.jsonl'
chunks_file = project / 'data/adaptation/chunks/chunks_clean.jsonl'


def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(p):
    with p.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_json(name, item):
    with (out / name).open('x', encoding='utf-8') as stream:
        json.dump(item, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def number(t):
    t = str(t).strip()
    return ('-' if t.startswith(('-', '(')) else '') + ''.join(c for c in t if c.isdigit())


# Labels and amounts transcribed from the source PDF images in this review.
# The two amounts are the printed closing and opening columns, in that order.
groups = [
    ('BID', 36, '7 · Phân tích dư nợ theo thời gian gốc của khoản vay', [8],
     'BCTHTC trang 8 dẫn Thuyết minh 7 ở dòng Cho vay khách hàng. Ba nhóm kỳ hạn trên trang 36 cộng thành 2.501.807.043 và 2.372.955.074 triệu VND, bằng số dư hai cột của dòng đó.', [
       (1, 'Nợ ngắn hạn (Dưới 1 năm)', '1.516.451.065', '1.441.586.157'),
       (2, 'Nợ trung hạn (Từ 1 tới 5 năm)', '168.606.264', '164.058.293'),
       (3, 'Nợ dài hạn (Trên 5 năm)', '816.749.714', '767.310.624')]),
    ('BID', 38, '10 · Góp vốn, đầu tư dài hạn', [8],
     'BCTHTC trang 8 dẫn Thuyết minh 10 và liệt kê cùng bốn cấu phần, gồm cả dự phòng âm. Bốn dòng đều khớp ở hai cột.', [
       (1, 'Các khoản đầu tư vào công ty liên doanh', '3.423.613', '3.083.714'),
       (2, 'Các khoản đầu tư vào công ty liên kết', '1.179.542', '1.211.083'),
       (3, 'Các khoản đầu tư dài hạn khác', '182.941', '183.050'),
       (4, 'Dự phòng giảm giá đầu tư dài hạn khác', '(104.197)', '(104.203)')]),
    ('BID', 39, '11 · Tài sản Có khác', [8],
     'BCTHTC trang 8 dẫn Thuyết minh 11. Tên và hai số dư của cả bốn khoản mục khớp trực tiếp.', [
       (1, 'Các khoản phải thu', '32.756.625', '32.944.317'),
       (2, 'Các khoản lãi, phí phải thu', '29.323.484', '28.145.159'),
       (3, 'Tài sản thuế thu nhập doanh nghiệp hoãn lại', '27.678', '27.682'),
       (4, 'Tài sản Có khác', '5.939.459', '4.736.845')]),
    ('BID', 40, '13 · Tiền gửi và vay các TCTD khác', [9],
     'BCTHTC trang 9 dẫn Thuyết minh 13. Tổng 372.325.267 và 417.965.201 triệu VND khớp. Hai dòng tiền gửi cộng thành khoản tiền gửi ở báo cáo chính. Vay chiết khấu, tái chiết khấu nằm dưới dòng vay bằng VND trong cùng bảng.', [
       (1, 'Tiền gửi không kỳ hạn của các TCTD khác', '254.081.879', '252.498.923'),
       (2, 'Tiền gửi có kỳ hạn của các TCTD khác', '78.175.536', '139.974.514'),
       (3, 'Vay các TCTD khác', '40.067.852', '25.491.764'),
       (4, 'Trong đó: Vay chiết khấu, tái chiết khấu', '5.608.760', '11.849.500')]),
    ('BID', 40, '14 · Tiền gửi của khách hàng', [9],
     'BCTHTC trang 9 dẫn Thuyết minh 14. Bốn loại tiền gửi cộng thành đúng tổng 2.261.489.130 và 2.222.991.628 triệu VND.', [
       (5, 'Tiền gửi không kỳ hạn', '455.008.933', '469.554.645'),
       (6, 'Tiền gửi có kỳ hạn', '1.790.591.105', '1.738.093.116'),
       (7, 'Tiền gửi vốn chuyên dụng', '10.371.467', '10.326.526'),
       (8, 'Tiền gửi ký quỹ', '5.517.595', '5.017.341')]),
    ('BID', 41, '16 · Phát hành giấy tờ có giá', [9],
     'BCTHTC trang 9 dẫn Thuyết minh 16. Tổng 301.731.655 và 225.407.774 triệu VND khớp. Dòng từ 05 năm trở lên có cặp 5.500.320 thuộc nhóm Trái phiếu, phân biệt với dòng cùng nhãn trong Chứng chỉ tiền gửi.', [
       (2, 'Từ 05 năm trở lên (nhóm Trái phiếu)', '5.500.320', '5.500.320'),
       (3, 'Trái phiếu tăng vốn BIDV', '64.027.423', '57.886.127')]),
    ('BID', 41, '17 · Các khoản phải trả và công nợ khác', [9],
     'BCTHTC trang 9 dẫn Thuyết minh 17. Ba dòng cộng thành đúng 18.841.838 và 25.940.546 triệu VND.', [
       (4, 'Các khoản phải trả nội bộ', '3.384.477', '6.860.518'),
       (5, 'Các khoản phải trả bên ngoài', '14.458.643', '16.019.587'),
       (6, 'Quỹ khen thưởng, phúc lợi', '998.718', '3.060.441')]),
    ('BID', 45, '27 · Tiền và các khoản tương đương tiền', [8, 13],
     'BCLCTT trang 13 dẫn mục 27 ở dòng tiền cuối kỳ và ghi số đầu kỳ của kỳ này là 530.277.690 triệu VND, bằng tổng cột phải tại mục 27. Hai dòng tiền mặt và tiền gửi NHTW cũng khớp riêng với BCTHTC trang 8. BCTHTC không dẫn mục 27 tại hai dòng này. Tiền gửi tại các TCTD khác trên BCTHTC gồm phạm vi rộng hơn. Trang 16 tách thuyết minh của BCTHTC và BCLCTT. Chưa thấy ngày tuyệt đối cho cột đầu kỳ của mục 27.', [
       (10, 'Tiền mặt, vàng bạc, đá quý', '12.509.838', '13.075.066'),
       (11, 'Tiền gửi tại Ngân hàng Trung ương', '117.294.507', '123.629.833'),
       (12, 'Tiền gửi tại các TCTD khác', '392.346.110', '393.572.791')]),
    ('GAS', 36, '12 · Chi phí chờ phân bổ', [8],
     'BCTHTC riêng trang 8 dẫn mục 12 ở cả mã 161 và 271. Tổng ngắn hạn 11.798.754.947 và 26.909.177.977 VND khớp mã 161. Mục 12 còn có nhóm dài hạn cùng header, tổng 2.460.830.898.481 và 2.821.207.336.756 VND khớp mã 271. Dòng khí bao tiêu thuộc nhóm dài hạn.', [
       (1, 'Chi phí quảng cáo, truyền thông', '2.109.750.001', '16.680.731.478'),
       (2, 'Chi phí mua bảo hiểm (ngắn hạn)', '1.325.993.625', '1.382.759.763'),
       (3, 'Khác (chi phí chờ phân bổ ngắn hạn)', '8.363.011.321', '8.845.686.736'),
       (4, 'Chi phí mua khí bao tiêu (*)', '1.872.395.471.365', '2.122.645.029.982')]),
    ('GAS', 41, '20 · Phải trả khác', [9],
     'BCTHTC riêng trang 9 dẫn mục 20 ở mã 320 và 338. Tổng ngắn hạn 137.660.884.963 và 122.145.261.002 VND khớp mã 320, tổng dài hạn 17.420.345.278 và 15.113.055.912 VND khớp mã 338. Dòng Trong đó là phần chi tiết của đúng nhóm phía trên, dùng chung header.', [
       (1, 'Ký quỹ, ký cược ngắn hạn', '867.194.678', '1.338.771.789'),
       (2, 'Khác (phải trả ngắn hạn khác)', '51.941.492.648', '37.643.774.518'),
       (3, 'Trong đó, phải trả ngắn hạn khác là các bên liên quan chủ yếu', '38.333.172.184', '32.375.656.149'),
       (4, 'Ký quỹ, ký cược dài hạn', '17.420.345.278', '15.113.055.912'),
       (5, 'Trong đó, phải trả dài hạn khác là các bên liên quan chủ yếu', '2.291.872.523', '1.803.073.619')]),
]

conflicts = {x['chunk_id']: x for x in read(phase3 / 'NEW_WRONG_PUBLICATIONS.jsonl')}
chunks = {x['chunk_id']: x for x in read(chunks_file) if x['chunk_id'] in conflicts}
gold = {x['chunk_id']: x for x in read(gold_file) if x['chunk_id'] in conflicts}
pdf_names = {x['source_file'].split('_', 1)[0]: x['source_file'] for x in conflicts.values()}
assert sha(gold_file) == json.loads((gold_file.parent / 'manifest.json').read_text(encoding='utf-8'))['corrected_gold_sha256']
audited = []
for ticker, page, note, ref, proof, items in groups:
    pdf = pdf_names[ticker]
    for ordinal, label, current, opening in items:
        key = f'{Path(pdf).stem}_p{page:04d}_table_{ordinal:03d}'
        assert key in conflicts and conflicts[key]['source_page'] == page
        g = gold[key]
        mappings = g['gold_value_period_mappings']
        assert g['annotation_status'] == 'HUMAN_APPROVED' and len(mappings) == 2
        m0, m1 = mappings
        assert m1['value_index'] == m1['source_column_ordinal'] == 1
        assert m1['child_header']['raw_text'] == 'Số đầu kỳ'
        assert m1['canonical_period'] == {'type': 'POINT_IN_TIME', 'date': '2026-01-01'}
        discrepancy = [{'value_index': i, 'pdf_value': printed, 'extracted_value': m['source_value']}
                       for i, m, printed in [(0, m0, current), (1, m1, opening)] if number(m['source_value']) != number(printed)]
        supported = note[:2] != '27'
        audited.append({
            'chunk_id': key, 'pdf': pdf, 'pdf_page': page, 'note': note,
            'source_row_label': label, 'extracted_row_label': chunks[key]['context']['row_label'],
            'value_index': 1, 'source_column_ordinal': 1, 'source_header': 'Số đầu kỳ',
            'pdf_closing_value': current, 'pdf_opening_value': opening, 'gold_opening_date': m1['canonical_period']['date'],
            'proposed_opening_date': '2025-12-31' if supported else None,
            'review_status': 'SOURCE_SUPPORTS_2025_12_31' if supported else 'SOURCE_DATE_NOT_UNIQUE',
            'comparison_policy_pdf_page': 16, 'linked_pdf_pages': ref, 'source_reason': proof,
            'extraction_discrepancies': discrepancy,
        })
assert len(audited) == 36 and {x['chunk_id'] for x in audited} == set(conflicts)
assert Counter(x['review_status'] for x in audited) == {'SOURCE_SUPPORTS_2025_12_31': 33, 'SOURCE_DATE_NOT_UNIQUE': 3}
with (out / 'GOLD_36_SOURCE_REVIEW.jsonl').open('x', encoding='utf-8') as stream:
    for rec in audited:
        stream.write(json.dumps(rec, ensure_ascii=False) + '\n')
write_json('GOLD_36_SOURCE_REVIEW_SUMMARY.json', {
    'review_records': len(audited),
    'review_counts': Counter(x['review_status'] for x in audited),
    'extraction_discrepancies': [{'chunk_id': x['chunk_id'], 'details': x['extraction_discrepancies']}
                                 for x in audited if x['extraction_discrepancies']],
    'input_sha256': {str(f.relative_to(project)): sha(f) for f in (gold_file, chunks_file,
        phase3 / 'NEW_WRONG_PUBLICATIONS.jsonl', *(project / 'data/adaptation/pdf' / n for n in pdf_names.values()))},
    'gold_updated': False, 'phase3_rescored': False, 'final_accessed': False,
})
print(Counter(x['review_status'] for x in audited))
for name in audited:
    if name['extraction_discrepancies']:
        print(name['chunk_id'], name['extraction_discrepancies'])
