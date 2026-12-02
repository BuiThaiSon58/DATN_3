from collections import Counter
import csv
import json
from pathlib import Path

from evaluate import ad, adapt_runs, a, b, bp, expected, historical, index, indexed_file, load, locked, out, p1, p2, rev, rows, save


labels = {'development': 'Development', 'adaptation_dev': 'Adaptation dev', 'adaptation_test': 'Adaptation test'}
exact = {'ps_em': ('original_chunk_exact', 'final_chunk_exact'), 'vpm_em': ('original_value_exact', 'final_value_exact')}
published_decisions = {'KEEP_VERIFIED', 'RECONCILE'}
versions = ('sgstr_v1_0', 'sgstr_v1_1')


def jsonl(name, items):
    with (out / name).open('x', encoding='utf-8', newline='\n') as stream:
        for item in items:
            stream.write(json.dumps(item, ensure_ascii=False) + '\n')


def frac(n, d):
    return {'n': n, 'd': d, 'rate': n / d if d else None}


def period(p):
    if not p:
        return None
    if p.get('type') == 'POINT_IN_TIME':
        return ['POINT_IN_TIME', p['date']] if p.get('date') else None
    if p.get('start') and p.get('end'):
        return ['RANGE', p['start'], p['end']]
    return None


def scored(split, method):
    p = out / 'scored' / split / method
    if split != 'development':
        return indexed_file(p / 'gold_evaluation_records.jsonl')
    with (p / 'candidate_outcomes.csv').open(encoding='utf-8-sig', newline='') as f:
        result = list(csv.DictReader(f))
    for x in result:
        for old, new in [('original_set_correct', 'original_chunk_exact'), ('final_set_correct', 'final_chunk_exact'),
                         ('original_mapping_correct', 'original_value_exact'), ('final_mapping_correct', 'final_value_exact')]:
            assert x[old] in ('True', 'False')
            x[new] = x[old] == 'True'
        for f in ('gold_period_keys', 'final_period_keys', 'initial_period_keys'):
            x[f] = json.loads(x[f])
    return index(result)


def metrics(rs):
    n = len(rs)
    ds = Counter(r['decision'] for r in rs)
    ans = {'records': n, 'decisions': {k: ds[k] for k in ('KEEP_VERIFIED', 'RECONCILE', 'ABSTAIN')}}
    issued = [r for r in rs if r['decision'] in published_decisions]
    for metric, (orig, final) in exact.items():
        correct0 = sum(r[orig] for r in rs)
        correct1 = sum(r[final] for r in rs)
        corrected = sum(not r[orig] and r[final] for r in rs)
        false = sum(r[orig] and not r[final] for r in rs)
        cp = sum(r[final] for r in issued)
        wrong = len(issued) - cp
        initial_mismatches = n - correct0
        assert correct1 - correct0 == corrected - false
        ans[metric] = dict(extracted=frac(correct0, n), final=frac(correct1, n), initial_mismatches=initial_mismatches,
                           corrected_mismatches=corrected, corrected_mismatch_rate=frac(corrected, initial_mismatches),
                           false_corrections=false, false_correction_rate=frac(false, correct0), net_error_reduction=correct1-correct0,
                           net_error_reduction_rate=frac(correct1-correct0, initial_mismatches),
                           correct_publications=cp, wrong_publications=wrong, issuance_precision=frac(cp, len(issued)),
                           issuance_coverage=frac(len(issued), n))
    return ans


def record_flags(old, new, orig, final):
    assert old[orig] == new[orig]
    pub0, pub1 = [r['decision'] in published_decisions for r in (old, new)]
    cor0, cor1 = old[final], new[final]
    return dict(transition=('CORRECT' if cor0 else 'WRONG') + '_TO_' + ('CORRECT' if cor1 else 'WRONG'),
                newly_introduced_false_correction=old[orig] and cor0 and not cor1,
                newly_introduced_wrong_publication=pub1 and not cor1 and not (pub0 and not cor0),
                wrong_publication_removed=pub0 and not cor0 and not (pub1 and not cor1),
                correct_publication_lost=pub0 and cor0 and not (pub1 and cor1),
                correct_publication_gained=pub1 and cor1 and not (pub0 and cor0))


def hypotheses(ev):
    items = ((ev.get('e2') or {}).get('temporal_resolution_audit') or {}).get('hypotheses') or []
    return {v['value_index']: v for v in items if v.get('relative_semantic') == 'BEGIN_PERIOD'}


def read_compact_evidence(path):
    result = {}
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            item = json.loads(line)
            e2 = item.get('e2') or {}
            key = item['chunk_id']
            assert key not in result
            result[key] = {'e2': {'status': e2.get('status'),
                'alignment_evidence': [{'published_period': a.get('published_period')} for a in e2.get('alignment_evidence') or []],
                'temporal_resolution_audit': {'hypotheses': list(hypotheses(item).values())}}}
    return result


def detail(h, gold):
    if h is None:
        return {'status': 'MISSING_HYPOTHESIS', 'gold': gold}
    candidate = period(h.get('candidate_period'))
    status = 'UNRESOLVED'
    if candidate and h.get('resolution_status') == 'RESOLVED':
        status = ('RESOLVED_UNSCORED' if gold is None else 'RESOLVED_CORRECT' if candidate == gold else 'RESOLVED_WRONG')
    trace = h.get('begin_period_evidence_trace') or {}
    rule = trace.get('resolution_rule') or (h.get('candidate_period') or {}).get('resolution_rule')
    return {'status': status, 'resolution_status': h.get('resolution_status'), 'decision_period': candidate,
            'gold': gold, 'rule': rule, 'trace': trace or None}


def summarize_values(items, version):
    group = [r[version] for r in items]
    stats = Counter(x['status'] for x in group)
    rc, rw = stats['RESOLVED_CORRECT'], stats['RESOLVED_WRONG']
    return {'values': len(group), 'counts': dict(stats), 'resolution_rate': frac(rc + rw + stats['RESOLVED_UNSCORED'], len(group)),
            'resolution_precision': frac(rc, rc + rw),
            'resolution_rules': dict(Counter(x['rule'] for x in group if x.get('rule'))),
            'unresolved_reasons': dict(Counter(x['resolution_status'] for x in group if x['status'] == 'UNRESOLVED'))}


scores, decisions, evidence, gold, clean = {}, {}, {}, {}, {}
adapt_gold = indexed_file(rev / 'value_period_gold.jsonl')
dev_gold = indexed_file(b / 'data/development/gold/value_period_gold.jsonl', 'record_id')
unverified_json = load(p1 / 'UNVERIFIED_OPENING_DATE_COHORT.json')
unverified = {s: set(unverified_json[k]) for s, k in labels.items()}
for split in labels:
    methods = versions if split == 'development' else tuple(adapt_runs)
    scores[split] = {}
    for name in methods:
        scores[split][name] = scored(split, name)
    decisions[split] = {}
    evidence[split] = {}
    for name, p in zip(versions, (historical[split], locked / split / 'sgstr')):
        decisions[split][name] = indexed_file(p / 'decisions.jsonl')
        evidence[split][name] = read_compact_evidence(p / 'source_evidence.jsonl')
    clean[split] = set(decisions[split][versions[0]])
    gold[split] = ({k: dev_gold[d['record_id']] for k, d in decisions[split][versions[0]].items()}
                   if split == 'development' else {k: adapt_gold[k] for k in clean[split]})
    eligible = {k for k, g in gold[split].items() if g['annotation_status'] == 'HUMAN_APPROVED'}
    assert len(clean[split]) == expected[split][0] and len(eligible) == expected[split][1]
    assert all(set(m) == eligible for m in scores[split].values())
    assert unverified[split] <= eligible
    for k in eligible:
        assert all(all(m[k][f[0]] == scores[split][versions[0]][k][f[0]] for f in exact.values()) for m in scores[split].values())
    scores[split]['extracted'] = {k: {**v, 'decision': 'NO_ISSUANCE', **{f[1]: v[f[0]] for f in exact.values()}}
                                  for k, v in scores[split][versions[0]].items()}

populations = {**{s: [s] for s in labels}, 'adaptation_combined': ['adaptation_dev', 'adaptation_test'], 'overall': list(labels)}


def selected_metrics(parts, method, subset='all'):
    combined = []
    for s in parts:
        if method not in scores[s]:
            return {'status': 'NO_FROZEN_COMPARABLE_PREDICTION'}
        for k, v in scores[s][method].items():
            if subset == 'all' or (k in unverified[s]) == (subset == 'unverified'):
                combined.append(v)
    return metrics(combined)


overall = {k: {m: selected_metrics(s, m) for m in ('extracted', *versions)} for k, s in populations.items()}
expect_reference = {'development': (735, 409, 0), 'adaptation_dev': (1298, 178, 0), 'adaptation_test': (716, 86, 6),
                    'adaptation_combined': (2014, 264, 6)}
reference_check = {}
for s, e in expect_reference.items():
    m = overall[s]['sgstr_v1_0']['ps_em']
    actual = [m['final']['n'], m['corrected_mismatches'], m['false_corrections']]
    reference_check[s] = {'observed': actual, 'expected': list(e), 'match': tuple(actual) == e}
adapt_ref = overall['adaptation_combined']['sgstr_v1_0']['ps_em']
reference_check['adaptation_publications'] = {'observed': [adapt_ref['correct_publications'], adapt_ref['wrong_publications']],
                                           'expected': [1155, 57], 'match': (adapt_ref['correct_publications'], adapt_ref['wrong_publications']) == (1155, 57)}
save('OVERALL_COMPARISON.json', {'metrics': overall, 'v1_0_reference_check': reference_check,
     'population_counts': {s: {'clean': v[0], 'human_approved': v[1], 'excluded': v[0] - v[1]} for s, v in expected.items()},
     'definitions': {'publication': sorted(published_decisions), 'mismatch_recovery_denominator': 'extracted mismatches',
                     'false_correction_denominator': 'extracted correct', 'VPM_EM': 'ordered value-period mappings all correct per row'}})
save('BASELINE_COMPARISON.json', {
    'metrics': {k: {m: selected_metrics(s, m) for m in ('extracted', *adapt_runs)} for k, s in populations.items()},
    'matched_contrasts': [
        {'methods': list(versions), 'isolates': 'BEGIN_PERIOD resolver', 'datasets': list(labels)},
        {'methods': ['semantic_v3_v1_1', 'pre_hsv_v1_1'], 'isolates': 'publication gate', 'datasets': list(labels)[1:]},
        {'methods': ['pre_hsv_v1_1', 'sgstr_v1_1'], 'isolates': 'HSV contract', 'datasets': list(labels)[1:]},
    ],
    'missing': 'Phase 2 did not freeze v1.1 Semantic V3 or Pre-HSV Development. Archived Development comparisons lack the current config provenance and are not substituted.'})
save('GOLD_SENSITIVITY_ANALYSIS.json', {k: {subset: {m: selected_metrics(s, m, subset)
     for m in ('extracted', *adapt_runs)} for subset in ('all', 'verified', 'unverified')} for k, s in populations.items()})


paired = []
for s in labels:
    for k in sorted(clean[s]):
        d0, d1 = [decisions[s][v][k] for v in versions]
        o, n = [scores[s][v].get(k) for v in versions]
        e = [evidence[s][v][k] for v in versions]
        g = gold[s][k]
        paired.append(dict(split=s, chunk_id=k, record_id=d0.get('record_id'), source_file=d0.get('source_file') or
                           g.get('source_file') or k.rsplit('_p', 1)[0] + '.pdf',
                           source_page=d0.get('source_page') or g.get('source_page'),
                           annotation_status=g['annotation_status'], unverified_gold=k in unverified[s],
                           before_decision=d0['decision'], after_decision=d1['decision'], before_reason=d0['reason'], after_reason=d1['reason'],
                           before_constraint=d0.get('constraints'), after_constraint=d1.get('constraints'),
                           before_e2=e[0].get('e2', {}).get('status'), after_e2=e[1].get('e2', {}).get('status'),
                           scores=None if o is None else {m: record_flags(o, n, *fields) for m, fields in exact.items()}))
pair_index = {(x['split'], x['chunk_id']): x for x in paired}
jsonl('DECISION_TRANSITIONS.jsonl', paired)
transition = {}
for cohort, parts in populations.items():
    transition[cohort] = {}
    for m in exact:
        rr = [x for x in paired if x['split'] in parts and x['scores']]
        counts = Counter(x['scores'][m]['transition'] for x in rr)
        f = Counter(f for x in rr for f, v in x['scores'][m].items() if f != 'transition' and v is True)
        transition[cohort][m] = {'transition': dict(counts), 'publication_and_false_correction_flags': dict(f),
             'net_correctness': counts['WRONG_TO_CORRECT'] - counts['CORRECT_TO_WRONG'],
             'gained_verified_labels': sum(not x['unverified_gold'] and x['scores'][m]['transition'] == 'WRONG_TO_CORRECT' for x in rr),
             'gained_unverified_labels': sum(x['unverified_gold'] and x['scores'][m]['transition'] == 'WRONG_TO_CORRECT' for x in rr)}
save('PAIRED_TRANSITION_SUMMARY.json', transition)


def full_row(x):
    s, k = x['split'], x['chunk_id']
    mapped = {m['value_index']: period(m['canonical_period']) for m in gold[s][k].get('gold_value_period_mappings', [])}
    h0, h1 = [hypotheses(evidence[s][v][k]) for v in versions]
    return {**x, 'gold_mappings': mapped,
            'begin_period': [{'value_index': i, 'v1_0': detail(h0.get(i), mapped.get(i)), 'v1_1': detail(h1.get(i), mapped.get(i))}
                             for i in sorted(h0.keys() | h1.keys())],
            'record_scores': {v: scores[s][v].get(k) for v in versions}}


flagged = {}
for name, field in (('CORRECT_TO_WRONG', 'transition'), ('NEW_FALSE_CORRECTIONS', 'newly_introduced_false_correction'),
                    ('NEW_WRONG_PUBLICATIONS', 'newly_introduced_wrong_publication')):
    flagged[name] = [x for x in paired if x['scores'] and any(f[field] == ('CORRECT_TO_WRONG' if field == 'transition' else True) for f in x['scores'].values())]
    jsonl(name + '.jsonl', (full_row(x) for x in flagged[name]))

phase_changes = rows(p2 / 'locked_regression/CHANGED_RECORDS.jsonl')
started = [x for x in paired if x['split'] == 'adaptation_test' and x['before_decision'] == 'ABSTAIN' and x['after_decision'] in published_decisions]
stopped = [x for x in paired if x['split'] == 'adaptation_test' and x['before_decision'] in published_decisions and x['after_decision'] == 'ABSTAIN']
for group, n in ((started, 127), (stopped, 16)):
    phase_set = {x['chunk_id'] for x in phase_changes if x['split'] == 'adaptation_test'
                 and (x['before_decision'], x['after_decision']) == (group[0]['before_decision'], group[0]['after_decision'])}
    assert len(group) == n and {x['chunk_id'] for x in group} == phase_set
cohort = rows(p1 / 'BEGIN_PERIOD_COHORT.jsonl')
fallback_ids = {r['chunk_id'] for r in cohort if r['split'] == 'Adaptation test' and r['rule'] ==
                'R3_VERIFIED_FINANCIAL_POSITION_PRIOR_YEAR_END' and r.get('correct') is False}
jsonl('NEW_PUBLICATIONS_127_ANALYSIS.jsonl', (full_row(x) for x in started))
jsonl('WITHDRAWN_PUBLICATIONS_16_ANALYSIS.jsonl', ({**full_row(x), 'in_locked_wrong_fallback_cohort': x['chunk_id'] in fallback_ids} for x in stopped))
exceptions = rows(a / 'EXPECTED_EVIDENCE_ABSTENTION_COHORT.jsonl')
assert len(exceptions) == 6 and {x['record_id'] for x in exceptions} == {f'R100{i}' for i in range(409, 415)}
exception_keys = {('development', e['chunk_id']) for e in exceptions}
exception_out = []
for ex in exceptions:
    k = ex['chunk_id']
    record = full_row(pair_index['development', k])
    h = next(x['v1_1'] for x in record['begin_period'] if x['value_index'] == ex['value_index'])
    published = any(v.get('published_period') for v in evidence['development'][versions[1]][k]['e2'].get('alignment_evidence', []))
    good = (record['after_decision'] == 'ABSTAIN' and h['status'] == 'UNRESOLVED' and h['trace'] and not published
            and h['gold'] == period(ex['ground_truth']) and h['trace']['abstain_reason'] in
            ('COMPARATIVE_AS_OF_DATE_MISSING', 'BEGIN_PERIOD_APPLICABILITY_UNVERIFIED'))
    exception_out.append({**record, 'fixture': ex, 'no_partial_publication': not published, 'exception_verified': bool(good)})
jsonl('EXPECTED_ABSTENTION_6_ANALYSIS.jsonl', exception_out)

lookup = {v: k for k, v in labels.items()}
values = []
for x in cohort:
    s, k, i = lookup[x['split']], x['chunk_id'], x['value_index']
    g = next((period(m['canonical_period']) for m in gold[s][k].get('gold_value_period_mappings', []) if m['value_index'] == i), None)
    hs = [hypotheses(evidence[s][v][k]).get(i) for v in versions]
    values.append({'split': s, 'chunk_id': k, 'value_index': i, 'v1_0': detail(hs[0], g), 'v1_1': detail(hs[1], g),
                   'annotation_status': gold[s][k]['annotation_status'], 'unverified_gold': k in unverified[s]})
assert len({(v['split'], v['chunk_id'], v['value_index']) for v in values}) == len(values)
jsonl('BEGIN_PERIOD_VALUES.jsonl', values)
save('BEGIN_PERIOD_COMPARISON.json', {name: {
    'values': {v: summarize_values([x for x in values if x['split'] in parts], key)
               for v, key in zip(versions, ('v1_0', 'v1_1'))},
    'records': {v: metrics([scores[s][v][k] for s, k in sorted({(x['split'], x['chunk_id']) for x in values if x['split'] in parts})
                            if k in scores[s][v]]) for v in versions}} for name, parts in populations.items()})

diag = load(p1 / 'BEGIN_PERIOD_DIAGNOSTIC.json')
conflict_ids = {x['chunk_id'] for doc in diag.values() for x in doc['records']}
corrected_ids = {x['chunk_id'] for x in rows(rev / 'opening_date_changes.jsonl')}
assert len(conflict_ids) == 149 and len(corrected_ids) == 91 and corrected_ids <= conflict_ids


def conflict_summary(ids):
    s = 'adaptation_test'
    vv = [v for v in values if v['split'] == s and v['chunk_id'] in ids]
    rr = [pair_index[s, k] for k in sorted(ids)]
    assert len({v['chunk_id'] for v in vv}) == len(ids)
    return {'locked_records': len(ids), 'values': {k: summarize_values(vv, k) for k in ('v1_0', 'v1_1')},
            'no_longer_conflict_records': sum(x['after_reason'] != 'TABLE_AS_OF_DATE_CONFLICT' for x in rr),
            'records_with_resolved_begin_period': len({x['chunk_id'] for x in vv if x['v1_1']['status'].startswith('RESOLVED_')}),
            'blocked_after_resolved_by_reason': dict(Counter(x['after_reason'] for x in rr if x['after_decision'] == 'ABSTAIN'
                and any(v['chunk_id'] == x['chunk_id'] and v['v1_1']['status'].startswith('RESOLVED_') for v in vv))),
            'new_full_record_correctness': {m: sum(x['scores'] is not None and x['scores'][m]['transition'] == 'WRONG_TO_CORRECT' for x in rr) for m in exact},
            'overall': {v: metrics([scores[s][v][k] for k in sorted(ids) if k in scores[s][v]]) for v in versions},
            'decision_records': [{'chunk_id': x['chunk_id'], 'annotation_status': x['annotation_status'],
                                  'decision': x['after_decision'], 'reason': x['after_reason'], 'scores': x['scores']} for x in rr]}


save('DATE_CONFLICT_149_COMPARISON.json', conflict_summary(conflict_ids))
save('GOLD_CORRECTED_91_COMPARISON.json', conflict_summary(corrected_ids))
