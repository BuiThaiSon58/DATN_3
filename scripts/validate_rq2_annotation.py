"""Read-only structural checks for simplified RQ2 annotation, not evaluation."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'data/gold/rq2'
SUPPORT = BASE / 'support_annotation'
RULES = BASE / 'rules/inference_rules.json'


def load(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate JSON field: {key}')
            result[key] = value
        return result
    raw = path.read_text(encoding='utf-8-sig')
    def parse(value):
        return json.loads(value, object_pairs_hook=unique,
                          parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
    return [parse(line) for line in raw.splitlines() if line.strip()] if path.suffix == '.jsonl' else parse(raw)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def no_workflow_fields(value):
    forbidden = {'review_id', 'pending_review_ids', 'human_adjudication', 'human_approval',
                 'reviewer', 'sha256', 'draft_provenance', 'rank', 'score', 'relevance', 'accept'}
    if isinstance(value, dict):
        for key, item in value.items():
            require(key not in forbidden and not key.endswith(('status', 'history')), f'Unexpected workflow/ranking field: {key}')
            no_workflow_fields(item)
    elif isinstance(value, list):
        for item in value:
            no_workflow_fields(item)


def unique_index(rows, key, label):
    result = {}
    for row in rows:
        require(row[key] not in result, f'Duplicate {label}: {row[key]}')
        result[row[key]] = row
    return result


def validate(form, evidence, rules, requirements, pool):
    for content in (form, evidence, rules):
        no_workflow_fields(content)
    expected_queries = unique_index(requirements, 'query_id', 'requirement query')
    queries = unique_index(form['queries'], 'query_id', 'annotation query')
    sources = unique_index(evidence['queries'], 'query_id', 'evidence query')
    pools = unique_index(pool, 'query_id', 'pool query')
    require(set(queries) == set(expected_queries) == set(sources), 'Query populations differ')
    registry = {}
    for rule in rules['rules']:
        key = (rule['rule_id'], rule['rule_version'])
        require(key not in registry, f'Duplicate rule: {key}')
        require(rule.get('expression') and rule.get('applicability_conditions'), f'Incomplete rule: {key}')
        registry[key] = rule
    counts = dict(queries=len(queries), units=0, query_candidates=0, rules=len(registry), filled_units=0)
    for qid, query in queries.items():
        require(query['query_text'] == expected_queries[qid]['query_text'], f'Query text changed: {qid}')
        candidates = unique_index(sources[qid]['candidates'], 'display_id', f'{qid} display')
        chunk_ids = [c['chunk_id'] for c in candidates.values()]
        require(len(candidates) == 30 and len(set(chunk_ids)) == 30, f'Expected 30 unique candidates: {qid}')
        require(qid in pools and set(chunk_ids) == {c['chunk_id'] for c in pools[qid]['candidates']}, f'Frozen pool membership changed: {qid}')
        counts['query_candidates'] += len(candidates)
        units = unique_index(query['units'], 'unit_id', f'{qid} unit')
        expected_units = unique_index(expected_queries[qid]['required_evidence_units'], 'unit_id', f'{qid} expected unit')
        require(set(units) == set(expected_units), f'Unit population changed: {qid}')
        for uid, unit in units.items():
            counts['units'] += 1
            for field in ('unit_type', 'description'):
                require(unit[field] == expected_units[uid][field], f'Requirement changed: {qid}/{uid}/{field}')
            require(isinstance(unit.get('note'), str), f'Note must be text: {qid}/{uid}')
            selected = unit['support_sets']
            counts['filled_units'] += selected is not None
            for label, groups in (('support_sets', selected), ('suggested_support_sets', unit['suggested_support_sets'])):
                if groups is None:
                    require(label == 'support_sets', 'Suggestions must be a list')
                    continue
                require(isinstance(groups, list), f'{qid}/{uid}: groups must be a list')
                seen = []
                for group in groups:
                    require(isinstance(group, list) and group, f'{qid}/{uid}: empty group')
                    require(all(isinstance(c, str) and c in candidates for c in group), f'{qid}/{uid}: unknown candidate')
                    require(len(group) == len(set(group)), f'{qid}/{uid}: repeated candidate')
                    group_set = set(group)
                    require(not any(previous <= group_set or group_set <= previous for previous in seen), f'{qid}/{uid}: duplicate/non-minimal groups')
                    seen.append(group_set)
            for proposal in unit['combination_proposals']:
                require(all(c in candidates for c in proposal['candidates']), f'{qid}/{uid}: invalid combination candidate')
                if proposal.get('rule_id'):
                    key = (proposal['rule_id'], proposal['rule_version'])
                    require(key in registry, f'{qid}/{uid}: unknown rule version {key}')
                    require('UNIT_DERIVATION' in registry[key]['usage_scope'], f'{qid}/{uid}: answer composition cannot derive a unit')
    return counts


def main():
    try:
        counts = validate(load(SUPPORT / 'annotate.json'), load(SUPPORT / 'evidence.json'), load(RULES),
                          load(BASE / 'query_requirements.jsonl'),
                          load(ROOT / 'data/output/rq1/shared/v2/query_candidates_v2.jsonl'))
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f'Invalid annotation structure: {error}')
    print(json.dumps(counts, ensure_ascii=False))
    print('Structure checked only. No semantic approval, Gold publication, metrics, or file writes.')


if __name__ == '__main__':
    main()
