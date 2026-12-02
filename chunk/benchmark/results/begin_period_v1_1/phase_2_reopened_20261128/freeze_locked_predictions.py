from collections import Counter
import hashlib
import json
from pathlib import Path
import tarfile


output = Path(__file__).resolve().parent
benchmark = output.parents[2]
staging = benchmark.parents[1] / '.sgstr_bp11_final'
phase_1 = output.parent / 'phase_1'
amendment = output.parent / 'phase_1_amendment_reopening_20261128'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def save(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def keyed_ids(path):
    ids = [row['chunk_id'] for row in rows(path)]
    assert len(set(ids)) == len(ids), path
    return set(ids)


refs = {
    'development': 'development/sgstr_v1_0_official_20261128',
    'adaptation_dev': 'adaptation/dev/sgstr_v1_0_recheck_20261126',
    'adaptation_test': 'adaptation/test/sgstr_main_verified_c8',
}
expected_counts = {'development': 812, 'adaptation_dev': 1936, 'adaptation_test': 1003}
runtime = staging / 'chunk/benchmark'
adaptation = runtime / 'data/adaptation'
development_ids = keyed_ids(runtime / 'source/benchmark_records.jsonl')
adaptation_chunks = rows(adaptation / 'chunks/chunks_clean.jsonl')
adaptation_ids = {}
for part in ('dev', 'test'):
    sources = {r['source_file'] for r in rows(adaptation / f'splits/{part}/pdf_manifest.jsonl')}
    selected_ids = [r['chunk_id'] for r in adaptation_chunks if r['source_file'] in sources and r.get('chunk_type') == 'table_row']
    adaptation_ids[part] = set(selected_ids)
    assert len(adaptation_ids[part]) == len(selected_ids), part
inputs = {'development': development_ids, **{f'adaptation_{k}': v for k, v in adaptation_ids.items()}}

jobs = []
artifacts = {}
for split, reference in refs.items():
    expected = keyed_ids(benchmark / 'results' / reference / 'decisions.jsonl')
    assert len(expected) == expected_counts[split]
    assert inputs[split] == expected, (split, len(inputs[split]), len(expected))
    methods = ['sgstr'] if split == 'development' else ['sgstr', 'pre_hsv', 'semantic_v3']
    for method in methods + (['semantic_v3_v1_0'] if split == 'adaptation_dev' else []):
        folder = (output / 'reference_v1_0/adaptation_dev/semantic_v3_predictions' if method.endswith('_v1_0')
                  else output / 'predictions_locked' / split / method)
        manifest = load(folder / 'manifest.json')
        config = load(benchmark / 'configs/methods' / (method.removesuffix('_v1_0') + '.json'))
        assert all(manifest[k] == value for k, value in config.items()
                   if k != 'semantic_publication_gate' or split != 'development')
        assert manifest['gold_accessed'] is False and manifest['query_accessed'] is False
        assert manifest['records'] == expected_counts[split]
        for key in ('decisions', 'source_evidence', 'page_processing'):
            path = folder / (key + '.jsonl')
            digest = sha(path)
            assert digest == manifest[key + '_sha256'], path
            artifacts[path.relative_to(output).as_posix()] = digest
            if key != 'page_processing':
                assert keyed_ids(path) == expected, path
            else:
                assert len(rows(path)) == manifest['pages'], path
        relative = (folder / 'manifest.json').relative_to(output).as_posix()
        artifacts[relative] = sha(folder / 'manifest.json')
        if split != 'development':
            assert manifest['chunks_sha256'] == sha(adaptation / 'chunks/chunks_clean.jsonl')
        jobs.append({'split': split, 'method': method, 'resolver_version': 'v1.0' if method.endswith('_v1_0') else 'v1.1 Candidate',
                     'configuration': config, 'records': manifest['records'], 'pages': manifest['pages'],
                     'manifest': relative, 'input_chunk_ids_match_reference': True})

release = benchmark / 'releases/v1.0'
old = load(release / 'freeze_manifest.json')
archive = output / 'sgstr_v1_1_candidate_locked_source.tar.gz'
changed = {}
with tarfile.open(archive, 'r:gz') as snapshot:
    for name, original in old['archived_file_sha256'].items():
        blob = snapshot.extractfile(name).read()
        digest = hashlib.sha256(blob).hexdigest()
        if original != digest:
            changed[name] = digest
        assert digest == sha(staging / name), name
    helper = 'chunk/benchmark/src/sgstr/begin_period.py'
    assert hashlib.sha256(snapshot.extractfile(helper).read()).hexdigest() == sha(staging / helper)
assert list(changed) == ['chunk/benchmark/src/sgstr/temporal_pipeline.py']
approved = load(amendment / 'PHASE_1_AMENDMENT_MANIFEST.json')
phase1_manifest = load(phase_1 / 'PHASE_1_FINAL_MANIFEST.json')
for name, digest in approved['release_checksums'].items():
    assert sha(release / name) == digest
for name, digest in approved['inputs_sha256'].items():
    assert sha(benchmark / name) == digest
for name, digest in approved['outputs_sha256'].items():
    assert sha(amendment / name) == digest
for name, digest in phase1_manifest['reference_sha256'].items():
    assert sha(benchmark / name) == digest
for name, digest in phase1_manifest['phase_1_artifacts_sha256'].items():
    assert sha(phase_1 / name) == digest

input_paths = [runtime / 'source/benchmark_records.jsonl', runtime / 'source/pdf_split_manifest.jsonl',
               runtime / 'chunking/chunks_clean.jsonl', adaptation / 'chunks/chunks_clean.jsonl',
               *(adaptation / f'splits/{part}/pdf_manifest.jsonl' for part in ('dev', 'test'))]
pdf_and_cache = [*(runtime / 'pdf').rglob('*.pdf'), *(adaptation / 'pdf').rglob('*.pdf'),
                 *(runtime / 'chunking/dev/ocr_cache').rglob('*.json'),
                 *(runtime / 'chunking/test/ocr_cache').rglob('*.json'),
                 *(adaptation / 'chunks/ocr_cache').rglob('*.json')]
input_hashes = {p.relative_to(staging).as_posix(): sha(p) for p in sorted(set(input_paths + pdf_and_cache))}
legacy_sources = [p for p in (staging / 'data/gold').rglob('*') if p.is_file()]
assert legacy_sources and all(p.suffix in ('.py', '.pyc') for p in legacy_sources)
assert not (runtime / 'data/final_test').exists()
save(output / 'INFERENCE_MANIFEST.json', {
    'runs': jobs, 'staging': str(staging), 'input_sha256': input_hashes,
    'source_counts': {'pdf': sum(p.suffix == '.pdf' for p in pdf_and_cache), 'ocr_cache_files': sum(p.suffix == '.json' for p in pdf_and_cache)},
    'gold_read_by_runner': False, 'query_read_by_runner': False, 'final_accessed': False,
})
save(output / 'PREDICTION_FREEZE_MANIFEST.json', {
    'status': 'PREDICTIONS_FROZEN_PENDING_PHASE_3_APPROVAL',
    'date_local': '2026-11-28', 'timezone': 'Asia/Saigon', 'inference_runs': len(jobs),
    'gold_scoring_performed': False, 'final_accessed': False,
    'candidate_snapshot_sha256': sha(archive), 'inference_manifest_sha256': sha(output / 'INFERENCE_MANIFEST.json'),
    'environment_versions_sha256': sha(output / 'dependencies.json'),
    'environment_inventory_sha256': sha(output / 'environment_inventory.json'),
    'candidate_config_sha256': {p.name: sha(p) for p in sorted((output / 'candidate_configs').glob('*.json'))},
    'output_file_sha256': artifacts, 'gold_revision_sha256_before_scoring': approved['gold_revision_sha256'],
})
changed_records = rows(output / 'locked_regression/CHANGED_RECORDS.jsonl')
for split in refs:
    print(split, Counter((r['before_decision'], r['after_decision']) for r in changed_records if r['split'] == split))
print('Verified inference runs', len(jobs), 'output files', len(artifacts), 'input hashes', len(input_hashes))
