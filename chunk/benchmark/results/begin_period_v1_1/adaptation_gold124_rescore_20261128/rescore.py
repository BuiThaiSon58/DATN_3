"""Score both frozen SG-STR versions on the same revised Adaptation Gold."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


OUT = Path(__file__).resolve().parent
BENCH = OUT.parents[2]
STUDY = OUT.parent
PHASE2 = STUDY / "phase_2_reopened_20261128"
PHASE3 = STUDY / "phase_3_20261128"
REVISION = STUDY / "gold_opening_date_revision_124_20261128"
DATA = BENCH / "data/adaptation"
EVALUATOR = BENCH / "src/evaluation/evaluator.py"
METHODS = ("sgstr_v1_0", "sgstr_v1_1")
SPLITS = {"dev": 1926, "test": 997}
V10 = {
    "dev": BENCH / "results/adaptation/dev/sgstr_v1_0_recheck_20261126",
    "test": BENCH / "results/adaptation/test/sgstr_main_verified_c8",
}
METRICS = {
    "ps_em": ("original_chunk_exact", "final_chunk_exact"),
    "vpm_em": ("original_value_exact", "final_value_exact"),
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def indexed(path):
    records = rows(path)
    result = {r["chunk_id"]: r for r in records}
    assert len(result) == len(records), path
    return result


def write_json(name, data):
    with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def write_jsonl(name, records):
    with (OUT / name).open("x", encoding="utf-8", newline="\n") as stream:
        for r in records:
            stream.write(json.dumps(r, ensure_ascii=False) + "\n")


def ratio(n, d):
    return {"numerator": n, "denominator": d, "rate": n / d if d else None}


def metrics(records):
    n = len(records)
    publication = [r for r in records if r["decision"] in {"KEEP_VERIFIED", "RECONCILE"}]
    decisions = Counter(r["decision"] for r in records)
    result = {"records": n, "decisions": dict(decisions)}
    for name, (start, end) in METRICS.items():
        initial = sum(r[start] for r in records)
        final = sum(r[end] for r in records)
        corrected = sum(not r[start] and r[end] for r in records)
        false = sum(r[start] and not r[end] for r in records)
        correct = sum(r[end] for r in publication)
        assert final == initial + corrected - false
        result[name] = {
            "extracted": ratio(initial, n), "final": ratio(final, n),
            "initial_mismatches": n - initial, "corrected_mismatches": corrected,
            "mismatch_recovery": ratio(corrected, n - initial), "false_corrections": false,
            "false_correction_rate": ratio(false, initial), "net_error_reduction": final - initial,
            "correct_publications": correct, "wrong_publications": len(publication) - correct,
            "issuance_precision": ratio(correct, len(publication)),
            "issuance_coverage": ratio(len(publication), n),
        }
    return result


def evaluate(split, method, source, prior, freeze, gold_hash, chunks_hash):
    prior_summary = load(prior / "gold_evaluation_summary.json")
    original_hashes = prior_summary["integrity"]
    manifest = load(source / "manifest.json")
    config = load(BENCH / "configs/methods/sgstr.json")
    assert all(manifest[k] == v for k, v in config.items())
    assert manifest["status"] == "INFERENCE_COMPLETE_NO_GOLD_ACCESS"
    assert manifest["gold_accessed"] is False and manifest["query_accessed"] is False
    verified = {}
    for name in ("manifest.json", "decisions.jsonl", "source_evidence.jsonl"):
        path = source / name
        digest = sha(path)
        if method == "sgstr_v1_1":
            assert freeze["output_file_sha256"][path.relative_to(PHASE2).as_posix()] == digest
        if name != "manifest.json":
            field = path.stem + "_sha256"
            assert digest == manifest[field] == original_hashes[field]
        verified[name] = digest
    assert manifest["chunks_sha256"] == original_hashes["chunks_sha256"] == chunks_hash
    gold_count = SPLITS[split]
    assert manifest["records"] == (1936 if split == "dev" else 1003)
    dest = OUT / split / method
    dest.mkdir(parents=True, exist_ok=False)
    # The evaluator writes score files alongside these read-only inputs.
    for name in verified:
        os.link(source / name, dest / name)
    args = [sys.executable, str(EVALUATOR), "--benchmark-root", str(REVISION),
            "--chunking-root", str(DATA / "chunks"), "--run-dir", str(dest),
            "--include-pdf-manifest", str(DATA / "splits" / split / "pdf_manifest.jsonl")]
    with (dest / "evaluation.log").open("xb") as log:
        subprocess.run(args, check=True, stdout=log, stderr=subprocess.STDOUT)
    scored = load(dest / "gold_evaluation_summary.json")
    assert scored["population"]["gold_approved_rows"] == gold_count
    assert scored["population"]["all_table_rows"] == manifest["records"]
    assert scored["population"]["gold_excluded_rows"] == manifest["records"] - gold_count
    assert scored["integrity"]["gold_sha256"] == gold_hash
    assert scored["integrity"]["chunks_sha256"] == chunks_hash
    assert scored["integrity"]["decisions_sha256"] == verified["decisions.jsonl"]
    assert scored["integrity"]["source_evidence_sha256"] == verified["source_evidence.jsonl"]
    assert all(sha(source / n) == sha(dest / n) == h for n, h in verified.items())
    return verified, indexed(dest / "gold_evaluation_records.jsonl")


def main():
    revision = load(REVISION / "manifest.json")
    gold = REVISION / "value_period_gold.jsonl"
    changelog = REVISION / "opening_date_changes_additional_33.jsonl"
    freeze_path = PHASE2 / "PREDICTION_FREEZE_MANIFEST.json"
    phase3_path = PHASE3 / "PHASE_3_MANIFEST.json"
    phase3 = load(phase3_path)
    freeze = load(freeze_path)
    phase3_hash = sha(phase3_path)
    assert phase3_hash == revision["phase_3_manifest_sha256"]
    assert sha(freeze_path) == phase3["inputs_sha256"][freeze_path.relative_to(BENCH).as_posix()]
    evaluator_hash = sha(EVALUATOR)
    assert evaluator_hash == phase3["inputs_sha256"][EVALUATOR.relative_to(BENCH).as_posix()]
    gold_hash = sha(gold)
    assert gold_hash == revision["value_period_gold_sha256"]
    prior_gold = BENCH / revision["prior_revision"]
    assert sha(prior_gold) == revision["prior_revision_sha256"]
    assert sha(changelog) == revision["additional_change_log_sha256"]
    chunks_hash = sha(DATA / "chunks/chunks_clean.jsonl")
    changes = indexed(changelog)
    assert len(changes) == 33
    resolved = set(changes)
    prior_scores, scores, runs = {}, {}, {}
    for split, denominator in SPLITS.items():
        prior_scores[split], scores[split], runs[split] = {}, {}, {}
        for method in METHODS:
            prior = PHASE3 / "scored" / ("adaptation_" + split) / method
            for name in ("gold_evaluation_records.jsonl", "gold_evaluation_summary.json"):
                path = prior / name
                assert sha(path) == phase3["artifacts_sha256"][path.relative_to(PHASE3).as_posix()]
            prior_summary = load(prior / "gold_evaluation_summary.json")
            assert prior_summary["integrity"]["gold_sha256"] == revision["prior_revision_sha256"]
            prior_scores[split][method] = indexed(prior / "gold_evaluation_records.jsonl")
            source = V10[split] if method == "sgstr_v1_0" else PHASE2 / "predictions_locked" / ("adaptation_" + split) / "sgstr"
            verified, after = evaluate(split, method, source, prior, freeze, gold_hash, chunks_hash)
            before = prior_scores[split][method]
            assert before.keys() == after.keys() and len(after) == denominator
            assert {k for k in after if before[k] != after[k]} == (resolved if split == "test" else set())
            for k, row in after.items():
                for field in ("decision", "reason", "original_period_keys", "final_period_keys"):
                    assert row[field] == before[k][field], (k, field)
            scores[split][method] = after
            runs[split][method] = {"source": source.relative_to(BENCH).as_posix(), "input_sha256": verified}
            print(split, method, "scored", flush=True)
    assert scores["dev"][METHODS[0]].keys().isdisjoint(scores["test"][METHODS[0]])

    populations = {"adaptation_dev": ("dev",), "adaptation_test": ("test",), "adaptation_combined": ("dev", "test")}
    paired, table = {}, {}
    for population, parts in populations.items():
        table[population] = {}
        for method in METHODS:
            old = [r for s in parts for r in prior_scores[s][method].values()]
            new = [r for s in parts for r in scores[s][method].values()]
            table[population][method] = {"prior_gold": metrics(old), "new_gold": metrics(new)}
        paired[population] = {}
        for name, (_, field) in METRICS.items():
            count = Counter((r0[field], scores[s][METHODS[1]][k][field])
                            for s in parts for k, r0 in scores[s][METHODS[0]].items())
            paired[population][name] = {"both_correct": count[True, True], "wrong_to_correct": count[False, True],
                "correct_to_wrong": count[True, False], "both_wrong": count[False, False]}

    changes_scored = []
    for k, change in changes.items():
        info = {"chunk_id": k, "change": change, "methods": {}}
        for method in METHODS:
            before, after = (dataset["test"][method][k] for dataset in (prior_scores, scores))
            info["methods"][method] = {"decision": after["decision"],
                "prior_gold": {m: before[f[1]] for m, f in METRICS.items()},
                "new_gold": {m: after[f[1]] for m, f in METRICS.items()}}
        changes_scored.append(info)
    wrong_new = []
    for split in SPLITS:
        old, new = (scores[split][m] for m in METHODS)
        for k, after in new.items():
            before = old[k]
            if before["decision"] != "ABSTAIN" or after["decision"] not in {"KEEP_VERIFIED", "RECONCILE"}:
                continue
            wrong_metrics = [m for m, (_, f) in METRICS.items() if not after[f]]
            if wrong_metrics:
                wrong_new.append({"split": split, "chunk_id": k, "metrics": wrong_metrics, "v1_0": before, "v1_1": after,
                                  "opening_date_unresolved_in_reaudit": k in revision["unresolved_rows_preserved"]})

    write_json("OVERALL_COMPARISON.json", {"metrics": table, "paired_on_new_gold": paired, "runs": runs,
               "gold_sha256": gold_hash, "inference_run": False, "final_accessed": False})
    write_jsonl("CHANGED_GOLD_33_OUTCOMES.jsonl", changes_scored)
    write_jsonl("NEW_WRONG_PUBLICATIONS_ON_REVISED_GOLD.jsonl", wrong_new)

    scored_files = [OUT / s / m / n for s in SPLITS for m in METHODS
                    for n in ("gold_evaluation_records.jsonl", "gold_evaluation_summary.json")]
    scored_files += [OUT / n for n in ("OVERALL_COMPARISON.json", "CHANGED_GOLD_33_OUTCOMES.jsonl",
                           "NEW_WRONG_PUBLICATIONS_ON_REVISED_GOLD.jsonl", "rescore.py")]
    assert sha(gold) == gold_hash and sha(prior_gold) == revision["prior_revision_sha256"]
    assert sha(phase3_path) == phase3_hash and sha(EVALUATOR) == evaluator_hash
    write_json("RESCORE_MANIFEST.json", {"status": "POST_HOC_ADAPTATION_RESCORE_COMPLETE",
               "prior_phase_3_manifest_sha256": phase3_hash, "revised_gold_sha256": gold_hash,
               "prediction_freeze_manifest_sha256": sha(freeze_path), "evaluator_sha256": evaluator_hash,
               "clean_chunks_sha256": chunks_hash, "gold_changed_during_rescore": False, "new_predictions": False,
               "final_accessed": False, "outputs_sha256": {f.relative_to(OUT).as_posix(): sha(f) for f in scored_files}})
    print("Rescore complete.", {s: {m: r["new_gold"]["ps_em"]["final"] for m, r in x.items()} for s, x in table.items()}, flush=True)


if __name__ == "__main__":
    main()
