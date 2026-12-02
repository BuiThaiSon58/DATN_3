from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

out = Path(__file__).resolve().parent
root = out.parents[4] / '.sgstr_bp11_final'
bench = Path('chunk/benchmark')
environment = {**os.environ, 'PYTHONUTF8': '1', 'PYTHONPATH': os.pathsep.join(
    str(root / p) for p in (Path(), bench / 'src', bench / 'src/sgstr'))}


def run(job):
    split, method = job
    destination = out / 'predictions_locked' / split
    destination.mkdir(parents=True, exist_ok=True)
    hsv = 'verified_membership' if method == 'sgstr' else 'pre_verified_membership'
    args = ['--output-dir', str(destination / method), '--e2-change-level', 'SEMANTIC_V3', '--c8-contract', hsv]
    if method != 'semantic_v3':
        args.append('--semantic-publication-gate')
    entry = bench / 'src/sgstr/temporal_pipeline.py'
    if split != 'development':
        entry = bench / 'src/sgstr/pipeline.py'
        inputs = bench / 'data/adaptation'
        part = split.removeprefix('adaptation_')
        args.extend(['--deferred-root', str(inputs / 'pdf'), '--chunking-root', str(inputs / 'chunks'),
                     '--include-pdf-manifest', str(inputs / f'splits/{part}/pdf_manifest.jsonl')])
    with (destination / (method + '.log')).open('xb') as log:
        subprocess.run([sys.executable, str(entry), *args], cwd=root, env=environment,
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    print(split, method, 'PASS', flush=True)


if __name__ == '__main__':
    runs = [('development', 'sgstr')]
    runs.extend((split, method) for split in ('adaptation_dev', 'adaptation_test')
                for method in ('sgstr', 'pre_hsv', 'semantic_v3'))
    with ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(run, runs))
