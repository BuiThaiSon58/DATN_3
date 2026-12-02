from evaluate import adapt_runs, adaptation_source, evaluate, out


assert (out / 'ARTIFACT_CHAIN_VERIFICATION.json').is_file()
for split in ('adaptation_dev', 'adaptation_test'):
    for name, (method, version) in adapt_runs.items():
        folder = out / 'scored' / split / name
        if (folder / 'gold_evaluation_summary.json').is_file():
            continue
        if folder.exists():
            attempt = out / 'scoring_attempts' / split / name
            attempt.parent.mkdir(parents=True, exist_ok=True)
            assert not attempt.exists()
            folder.rename(attempt)
        evaluate((split, name, adaptation_source(split, name, method, version)))
