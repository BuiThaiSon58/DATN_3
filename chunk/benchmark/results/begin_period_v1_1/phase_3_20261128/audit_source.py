"""Audit frozen matched-balance evidence against cached source pages."""

from collections import Counter, defaultdict
from functools import lru_cache
import re
import unicodedata

import pymupdf

from evaluate import b, indexed_file, locked, out, save, staging


cache_root = staging / 'chunk/benchmark'
number = re.compile(r'(?<![\d.,])-?\(?\d{1,3}(?:[.,]\d{3}){2,}\)?(?![\d.,])')


def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower().replace('đ', 'd')) if not unicodedata.combining(c))


def is_primary(text):
    prefix = fold(text)[:1200]
    return re.search(r'(?m)^\W*(?:bao cao tinh hinh tai chinh|bang can doi ke toan)\b', prefix) and not re.search(
        r'thuyet minh bao cao|ban thuyet minh', prefix)


def label(s):
    return set(re.findall(r'[a-z]{2,}', fold(number.sub('', s)))) - {'cong', 'tong', 'vnd'}


@lru_cache(None)
def pages(split, pdf):
    stem = pdf.removesuffix('.pdf')
    if split == 'development':
        roots = [cache_root / 'chunking' / k / 'ocr_cache' / stem for k in ('dev', 'test')]
        pdf_path = next((cache_root / 'pdf').rglob(pdf))
    else:
        roots = [cache_root / 'data/adaptation/chunks/ocr_cache' / stem]
        pdf_path = next((cache_root / 'data/adaptation/pdf').rglob(pdf))
    import json
    result = {}
    for root in roots:
        for f in sorted(root.glob('p*.json')):
            page = int(f.name[1:5])
            raw = json.loads(f.read_text(encoding='utf-8-sig'))
            result.setdefault(page, {'text': raw.get('text', ''), 'words': raw.get('words', []), 'mode': 'OCR_CACHE'})
    with pymupdf.open(pdf_path) as document:
        for page, obj in enumerate(document, 1):
            if page not in result:
                result[page] = {'text': obj.get_text('text'), 'words': [], 'mode': 'NATIVE_TEXT'}
    return result


def matches(page, key, bbox=None):
    section = page['text'].splitlines()
    if bbox and page['words']:
        groups = defaultdict(list)
        for w in page['words']:
            if w['top'] >= bbox['top'] - 5 and w['top'] + w['height'] <= bbox['bottom'] + 5:
                groups[(w.get('block_num'), w.get('par_num'), w.get('line_num'))].append(w)
        section = [' '.join(w['text'] for w in sorted(g, key=lambda w: w['left'])) for g in groups.values()]
    result = []
    for pos, line in enumerate(section):
        tokens = [w.group() for w in number.finditer(line)]
        digit = [re.sub(r'\D', '', t) for t in tokens]
        for i in range(len(digit) - 1):
            if digit[i:i+2] == key:
                result.append({'line': pos + 1, 'text': line, 'signed_tokens': tokens[i:i+2]})
    return result


groups = {}
trace_count = 0
for split in ('development', 'adaptation_dev', 'adaptation_test'):
    folder = locked / split / 'sgstr'
    ds = indexed_file(folder / 'decisions.jsonl')
    es = indexed_file(folder / 'source_evidence.jsonl')
    for k, e in es.items():
        for hyp in ((e.get('e2') or {}).get('temporal_resolution_audit') or {}).get('hypotheses', []):
            t = hyp.get('begin_period_evidence_trace')
            if not t or not t['selected_date']:
                continue
            target = t['target_context']
            if target['table_scope_basis'] != 'MATCHED_COMPARATIVE_BALANCE_PAIR':
                continue
            trace_count += 1
            box = target['table_bbox']
            identity = (split, target['source_file'], target['page'], tuple(sorted(box.items())))
            group = groups.setdefault(identity, {'split': split, 'source_file': target['source_file'], 'page': target['page'],
                'table_bbox': box, 'source_header': t['header_evidence'], 'matched_pairs': target['matched_balance_pairs'],
                'accepted_clauses': t['accepted_evidence'], 'selected_date': t['selected_date'], 'records': []})
            group['records'].append({'chunk_id': k, 'value_index': hyp['value_index'], 'decision': ds[k]['decision'],
                                     'source_column_ordinal': target['source_column_ordinal'],
                                     'source_row_label': ((e.get('e1') or {}).get('selected') or {}).get('source_row_label')})

for group in groups.values():
    pdf_pages = pages(group['split'], group['source_file'])
    target = pdf_pages[group['page']]
    primary_pages = sorted(i for i, obj in pdf_pages.items() if is_primary(obj['text']))
    group['primary_pages'] = primary_pages
    group['target_excerpt'] = '\n'.join(target['text'].splitlines()[:14])
    group['target_reference_date_lines'] = [l for l in target['text'].splitlines()
        if re.search(r'\b\d{1,2}[/.-]\d{1,2}[/.-]\d{4}\b', l)][:16]
    group['target_relative_headers'] = [l for l in target['text'].splitlines()
        if re.search(r'(?:dau ky|cuoi ky|dau nam|cuoi nam)', fold(l))][:14]
    group['adjustment_or_reclassification_lines'] = [l for l in target['text'].splitlines()
        if re.search(r'dieu chinh|phan loai lai|trinh bay lai|hoi to', fold(l))][:12]
    candidates = []
    for key in group['matched_pairs']:
        target_rows = matches(target, key, group['table_bbox'])
        if not target_rows:
            target_rows = [{**m, 'geometry_confirmed': False} for m in matches(target, key)]
        direct = [{'page': i, **v} for i in primary_pages for v in matches(pdf_pages[i], key)]
        elsewhere = [{'page': i, **v} for i, pg in pdf_pages.items()
                     if i not in primary_pages and i != group['page'] for v in matches(pg, key)]
        lexical = any(label(a['text']) & label(c['text']) for a in target_rows for c in direct)
        candidates.append({'ordered_amount_pair': key, 'target_rows': target_rows, 'primary_matches': direct,
                           'other_matches_in_same_pdf': elsewhere, 'some_row_label_overlap': lexical,
                           'unique_primary_match': len(direct) == 1,
                           'same_signed_printed_amounts': any(a['signed_tokens'] == c['signed_tokens'] for a in target_rows for c in direct)})
    valid_clause = any(x['semantic_role'] == 'COMPARATIVE_AS_OF_DATE' and x['date'] == group['selected_date']
                       and x['applicability_status'] == 'APPLICABLE' for x in group['accepted_clauses'])
    group['support'] = candidates
    group['verified_comparative_role_in_trace'] = valid_clause
    group['evaluation'] = 'AMOUNT_PAIR_WITH_LABEL_CORROBORATION' if any(
        x['some_row_label_overlap'] and x['unique_primary_match'] for x in candidates) else 'AMOUNT_PAIR_WITHOUT_VERIFIED_ITEM_LINK'
    group['column_role_trace_limit'] = 'Trace gives ordered digit strings and target ordinal. It does not bind the matched numbers to the two source date columns in the primary statement.'

save('SOURCE_EVIDENCE_VALIDATION.json', {
    'scope': 'All resolved hypotheses where frozen candidate accepted a comparative note via the amount-pair rule',
    'source_basis': 'Frozen inference trace, existing OCR cache and native PDF text when the cache was unavailable',
    'resolved_matched_pair_hypotheses': trace_count, 'distinct_target_tables': len(groups),
    'table_findings': dict(Counter(g['evaluation'] for g in groups.values())),
    'contract_assessment': 'An ordered digit-string match alone does not certify the accounting line, units, column semantics, or adjusted presentation. Some matches have independent lexical support, recorded separately. Missing support is not verified by a score against Gold.',
    'tables': list(groups.values()),
})
print('Matched-pair source audit', trace_count, len(groups), Counter(g['evaluation'] for g in groups.values()))
