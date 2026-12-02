from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile


out = Path(__file__).resolve().parent
bp = out.parent
b = out.parents[2]
p1 = bp / 'phase_1'
a = bp / 'phase_1_amendment_reopening_20261128'
p2 = bp / 'phase_2_reopened_20261128'
rev = bp / 'gold_opening_date_review_20261128'
rel = b / 'releases/v1.0'
r = b / 'results'
ad = b / 'data/adaptation'
staging = b.parents[1] / '.sgstr_bp11_final'
dev_replay = out / 'development_evaluator_replay'
locked = p2 / 'predictions_locked'
historical = {
    'development': r / 'development/sgstr_v1_0_official_20261128',
    'adaptation_dev': r / 'adaptation/dev/sgstr_v1_0_recheck_20261126',
    'adaptation_test': r / 'adaptation/test/sgstr_main_verified_c8',
}
expected = {'development': (812, 812), 'adaptation_dev': (1936, 1926), 'adaptation_test': (1003, 997)}
adapt_runs = {
    'rule_based': ('rule_based', 'v1.0'),
    'semantic_v3_v1_0': ('semantic_v3', 'v1.0'),
    'pre_hsv_v1_0': ('pre_hsv', 'v1.0'),
    'sgstr_v1_0': ('sgstr', 'v1.0'),
    'semantic_v3_v1_1': ('semantic_v3', 'v1.1'),
    'pre_hsv_v1_1': ('pre_hsv', 'v1.1'),
    'sgstr_v1_1': ('sgstr', 'v1.1'),
}


def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def rows(p):
    with p.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def sha(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(name, value):
    with (out / name).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def check(root, hashes):
    for n, h in hashes.items():
        assert sha(root / n) == h, (root, n)


def index(records, field='chunk_id'):
    indexed = {row[field]: row for row in records}
    assert len(indexed) == len(records), field
    return indexed


def indexed_file(p, field='chunk_id'):
    return index(rows(p), field)


def preflight():
    m1 = load(p1 / 'PHASE_1_FINAL_MANIFEST.json')
    ma = load(a / 'PHASE_1_AMENDMENT_MANIFEST.json')
    m2 = load(p2 / 'PHASE_2_MANIFEST.json')
    mf = load(p2 / 'PREDICTION_FREEZE_MANIFEST.json')
    inf = load(p2 / 'INFERENCE_MANIFEST.json')
    approval = load(p2 / 'AMENDMENT_APPROVAL.json')
    assert m2['status'] == 'PHASE_2_READY' and 'phê duyệt' in approval['approval']
    assert approval['amendment_sha256'] == sha(a / 'PHASE_1_AMENDMENT_MANIFEST.json')
    assert mf['inference_runs'] == len(inf['runs']) == 8
    assert mf['status'] == 'PREDICTIONS_FROZEN_PENDING_PHASE_3_APPROVAL'
    assert not mf['gold_scoring_performed'] and not mf['final_accessed']
    hashes = [(bp, m2['inputs_sha256']), (p2, m2['outputs_sha256']), (p2, mf['output_file_sha256']),
              (b, m1['reference_sha256']), (p1, m1['phase_1_artifacts_sha256']), (b, ma['inputs_sha256']),
              (a, ma['outputs_sha256']), (rel, ma['release_checksums']), (staging, inf['input_sha256'])]
    for root, group in hashes:
        check(root, group)
    for name, field in [('INFERENCE_MANIFEST.json', 'inference_manifest_sha256'),
                        ('sgstr_v1_1_candidate_locked_source.tar.gz', 'candidate_snapshot_sha256'),
                        ('environment_inventory.json', 'environment_inventory_sha256'),
                        ('dependencies.json', 'environment_versions_sha256')]:
        assert sha(p2 / name) == mf[field], name
    check(p2 / 'candidate_configs', mf['candidate_config_sha256'])
    with tarfile.open(p2 / 'sgstr_v1_1_candidate_locked_source.tar.gz', 'r:gz') as tar:
        originals = load(rel / 'freeze_manifest.json')['archived_file_sha256']
        changed = [n for n, h in originals.items() if hashlib.sha256(tar.extractfile(n).read()).hexdigest() != h]
        assert changed == ['chunk/benchmark/src/sgstr/temporal_pipeline.py']
        for f in ('temporal_pipeline.py', 'begin_period.py'):
            assert hashlib.sha256(tar.extractfile('chunk/benchmark/src/sgstr/' + f).read()).hexdigest() == sha(p2 / 'candidate_source_locked' / f)
    assert sha(rev / 'value_period_gold.jsonl') == mf['gold_revision_sha256_before_scoring'] == load(rev / 'manifest.json')['corrected_gold_sha256']
    assert set(m['split'] for m in inf['runs']) == set(expected)
    run_keys = {(m['split'], m['method']) for m in inf['runs']}
    assert run_keys == {('development', 'sgstr'), ('adaptation_dev', 'semantic_v3_v1_0')} | {
        (s, m) for s in ('adaptation_dev', 'adaptation_test') for m in ('sgstr', 'pre_hsv', 'semantic_v3')}
    ref_ids = {s: indexed_file(p / 'decisions.jsonl').keys() for s, p in historical.items()}
    table_rows = rows(ad / 'chunks/chunks_clean.jsonl')
    for s in ('adaptation_dev', 'adaptation_test'):
        source = {x['source_file'] for x in rows(ad / f'splits/{s.split("_")[1]}/pdf_manifest.jsonl')}
        expected_ids = index([x for x in table_rows if x['chunk_type'] == 'table_row' and x['source_file'] in source]).keys()
        assert expected_ids == ref_ids[s]
    assert indexed_file(b / 'data/development/source/benchmark_records.jsonl').keys() == ref_ids['development']
    for job in inf['runs']:
        split, method = job['split'], job['method']
        method_config = load(b / 'configs/methods' / (method.removesuffix('_v1_0') + '.json'))
        assert job['resolver_version'] == ('v1.0' if method.endswith('_v1_0') else 'v1.1 Candidate')
        assert job['configuration'] == method_config
        path = p2 / job['manifest']
        manifest = load(path)
        assert manifest['records'] == job['records'] == expected[split][0]
        assert manifest['gold_accessed'] is False and manifest['query_accessed'] is False
        for field, value in method_config.items():
            if (field, split) == ('semantic_publication_gate', 'development'):
                assert value and 'if method != \'semantic_v3\':' in (p2 / 'run_candidate_locked.py').read_text(encoding='utf-8')
            else:
                assert manifest[field] == value, (path, field)
        for f in ('decisions', 'source_evidence', 'page_processing'):
            file = path.with_name(f + '.jsonl')
            assert sha(file) == manifest[f + '_sha256']
            if f != 'page_processing':
                assert indexed_file(file).keys() == ref_ids[split]
    archive = p1 / 'snapshot_v1_0'
    dev_eval_rel = 'chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py'
    taxonomy_rel = 'chunk/benchmark/scripts/sgstr_relative/failure_taxonomy.py'
    for f in (dev_eval_rel, taxonomy_rel):
        assert sha(archive / f) == originals[f], f
    current = b / 'scripts/sgstr_exact/evaluate_exact_sgstr.py'
    archived_text = (archive / dev_eval_rel).read_text(encoding='utf-8')
    old_paths = {'sealed/extracted_provenance.jsonl': 'extracted/extracted_provenance.jsonl',
                 'sealed/value_period_gold.jsonl': 'gold/value_period_gold.jsonl',
                 'source/benchmark_records.jsonl': 'source/benchmark_records.jsonl'}
    adjusted = archived_text.splitlines()
    for variable, (old_path, new_path) in zip(('initial_path', 'gold_path', 'registry_path'), old_paths.items()):
        old = ' / '.join(json.dumps(x) for x in old_path.split('/'))
        new_parent, new_file = ('data/development/' + new_path).rsplit('/', 1)
        new = (json.dumps(new_parent) + ' / ' + json.dumps(new_file) if variable == 'registry_path'
               else json.dumps(new_parent + '/' + new_file))
        line = '    ' + variable + ' = BENCH / ' + old
        adjusted[adjusted.index(line)] = '    ' + variable + ' = BENCH / ' + new
    assert adjusted == current.read_text(encoding='utf-8').splitlines(), 'Development evaluator changed beyond input path remapping'
    dev_ref = load(historical['development'] / 'evaluation/evaluation_summary.json')
    assert sha(b / 'data/development/extracted/extracted_provenance.jsonl') == dev_ref['extracted_provenance_sha256']
    for f in (dev_eval_rel, taxonomy_rel):
        dest = dev_replay / f
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(archive / f, dest)
        assert sha(dest) == originals[f]
    for old_path, new_path in old_paths.items():
        dest = dev_replay / 'chunk/benchmark' / old_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        source = b / 'data/development' / new_path
        shutil.copy2(source, dest)
        assert sha(dest) == sha(source)
    save('ARTIFACT_CHAIN_VERIFICATION.json', {'status': 'PASS', 'verified_hash_entries': sum(len(g) for _, g in hashes),
         'inference_runs': inf['runs'], 'development_evaluator_sha256': originals[dev_eval_rel],
         'development_current_evaluator_sha256': sha(current), 'development_current_diff': 'INPUT_PATHS_ONLY',
         'development_evaluator_executed': 'BYTE_IDENTICAL_V1_0_SNAPSHOT',
         'adaptation_evaluator_sha256': sha(b / 'src/evaluation/evaluator.py'),
         'phase_2_manifest_sha256': sha(p2 / 'PHASE_2_MANIFEST.json'),
         'prediction_freeze_manifest_sha256': sha(p2 / 'PREDICTION_FREEZE_MANIFEST.json'),
         'gold_revision_manifest_sha256': sha(rev / 'manifest.json'), 'final_accessed': False})


def adaptation_source(split, name, method, version):
    part = split.split('_')[1]
    if version == 'v1.1':
        return locked / split / method
    if method == 'sgstr':
        return historical[split]
    if name == 'semantic_v3_v1_0' and part == 'dev':
        return p2 / 'reference_v1_0/adaptation_dev/semantic_v3_predictions'
    return p1 / 'reference_rescore' / part / method


def evaluate(job):
    split, name, source = job
    dest = out / 'scored' / split / name
    dest.mkdir(parents=True, exist_ok=False)
    if split == 'development':
        tool = dev_replay / 'chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py'
        args = ['--inference-dir', str(source), '--output-dir', str(dest)]
    else:
        for f in ('manifest.json', 'decisions.jsonl', 'source_evidence.jsonl'):
            shutil.copy2(source / f, dest / f)
        manifest = load(dest / 'manifest.json')
        method, version = adapt_runs[name]
        cfg = load(b / 'configs/methods' / (method + '.json'))
        assert all(manifest[k] == v for k, v in cfg.items())
        assert manifest['gold_accessed'] is False and manifest['query_accessed'] is False
        for f in ('decisions', 'source_evidence'):
            assert sha(dest / (f + '.jsonl')) == manifest[f + '_sha256']
        reference_summary = (rev / 'sgstr_v1_0_rescore' / split.split('_')[1]
                             if method == 'sgstr' else source) / 'gold_evaluation_summary.json'
        if version == 'v1.0' and reference_summary.is_file():
            integrity = load(reference_summary)['integrity']
            assert all(sha(dest / (f + '.jsonl')) == integrity[f + '_sha256'] for f in ('decisions', 'source_evidence'))
        tool = b / 'src/evaluation/evaluator.py'
        args = ['--benchmark-root', str(rev), '--chunking-root', str(ad / 'chunks'), '--run-dir', str(dest),
                '--include-pdf-manifest', str(ad / f'splits/{split.split("_")[1]}/pdf_manifest.jsonl')]
    with (dest / 'evaluation.log').open('xb') as log:
        subprocess.run([sys.executable, str(tool), *args], check=True, stdout=log, stderr=subprocess.STDOUT)
    print(split, name, 'scored', flush=True)


if __name__ == '__main__':
    preflight()
    jobs = [('development', 'sgstr_v1_0', historical['development']),
            ('development', 'sgstr_v1_1', locked / 'development/sgstr')]
    for split in ('adaptation_dev', 'adaptation_test'):
        for name, (method, version) in adapt_runs.items():
            jobs.append((split, name, adaptation_source(split, name, method, version)))
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(evaluate, jobs))
