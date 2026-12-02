from collections import Counter
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

P = Path(__file__).resolve().parent
B = P.parents[2]
R = B / "results"
A = B / "data/adaptation"
REV = P.parent / "gold_opening_date_review_20261128"
REL = B / "releases/v1.0"

def read(p):
    with p.open(encoding="utf-8-sig") as f:
        return [json.loads(l) for l in f if l.strip()]

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def write(p, x):
    with p.open("x", encoding="utf8") as f:
        json.dump(x, f, ensure_ascii=False, indent=2)
        f.write("\n")

def key(m):
    c = m["canonical_period"]
    if c["type"] == "POINT_IN_TIME":
        return ("POINT_IN_TIME", c["date"])
    assert c["type"] == "RANGE"
    return ("RANGE", c["start"], c["end"])

def indexed(rs, field):
    result = {r[field]:r for r in rs}
    assert len(rs) == len(result)
    return result

def relative(p):
    return p.relative_to(B).as_posix()

release_hashes = {n:h for h,n in (l.split() for l in (REL/"checksums.sha256").read_text().splitlines())}
assert all(sha(REL/n)==h for n,h in release_hashes.items())
release_files = load(REL/"freeze_manifest.json")["archived_file_sha256"]
assert all(sha(P/"snapshot_v1_0"/n)==h for n,h in release_files.items())
meta = load(REV/"manifest.json")
original = A/"gold/value_period_gold.jsonl"
revision = REV/"value_period_gold.jsonl"
changes = REV/"opening_date_changes.jsonl"
audit_file = P/"OPENING_DATE_GOLD_AUDIT.json"
for f,field in ((original,"source_sha256"),(revision,"corrected_gold_sha256"),(changes,"change_log_sha256"),(audit_file,"source_audit_sha256")):
    assert sha(f)==meta[field]
audit = load(audit_file)
proposal = {(r["chunk_id"],r["value_index"]) for g in audit["groups"] if g["review_status"]=="PROPOSE_CHANGE_FROM_SOURCE" for r in g["mappings"]}
history = {(r["chunk_id"],r["value_index"]):r for r in read(changes)}
assert proposal==history.keys() and len(history)==91
old = indexed(read(original),"chunk_id")
new = indexed(read(revision),"chunk_id")
chunks_file = A/"chunks/chunks_clean.jsonl"
chunks = indexed(read(chunks_file),"chunk_id")
assert list(old)==list(new) and len(new)==2939
ordered,sets = {},{}
observed = set()
for k,y in new.items():
    x=old[k]
    assert {f:v for f,v in x.items() if f!="gold_value_period_mappings"}=={f:v for f,v in y.items() if f!="gold_value_period_mappings"}
    old_m=x["gold_value_period_mappings"]; new_m=y["gold_value_period_mappings"]
    assert len(old_m)==len(new_m)
    for a,b in zip(old_m,new_m):
        if a!=b:
            i=b["value_index"]; h=history[k,i]; observed.add((k,i))
            assert a["canonical_period"]==h["previous_period"] and b["canonical_period"]==h["corrected_period"]
            assert h["pdf"]==y["source_file"] and h["target_page"]==y["source_page"] and h["evidence_page"]==16
            assert h["previous_period"]=={"type":"POINT_IN_TIME","date":"2026-01-01"} and h["corrected_period"]=={"type":"POINT_IN_TIME","date":"2025-12-31"}
            assert {f:v for f,v in a.items() if f!="canonical_period"}=={f:v for f,v in b.items() if f!="canonical_period"}
    if y["annotation_status"]=="HUMAN_APPROVED":
        vals=chunks[k]["context"]["values"]
        assert [v["value_index"] for v in new_m]==list(range(len(vals)))
        assert all(m["source_value"]==v["raw_value"] and m["source_column_ordinal"]==v["source_column_ordinal"] for m,v in zip(new_m,vals))
        ordered[k]=[key(m) for m in new_m]
        sets[k]=sorted(set(ordered[k]))
assert observed==proposal and len(ordered)==2923
coverage={n:sum(len(g["mappings"]) for g in audit["groups"] if g["review_status"]==n) for n in {g["review_status"] for g in audit["groups"]}}
# Two grouped GAS entries are outside the literal child-header audit.
diag=load(P/"BEGIN_PERIOD_DIAGNOSTIC.json")
conflict={r["chunk_id"] for d in diag.values() for r in d["records"]}
audited={r["chunk_id"] for g in audit["groups"] for r in g["mappings"]}
grouped=conflict-audited
assert len(grouped)==2 and all("GAS" in k and "_p0034_" in k for k in grouped)
unverified={r["chunk_id"] for g in audit["groups"] if g["dataset"]=="adaptation" and g["review_status"]!="PROPOSE_CHANGE_FROM_SOURCE" for r in g["mappings"]}|grouped
out=P/"reference_rescore"
out.mkdir()
config_root=B/"configs/methods"
aliases=load(R/"artifact_paths.json")
def resolve(p):
    return p if p.is_file() else B/aliases[relative(p)]
folders={
 "dev":{"rule_based":R/"adaptation/dev/dev_abc","pre_hsv":R/"adaptation/dev/sgstr_ablation_replay_validation"},
 "test":{n:R/"adaptation/test/refactor_regression"/n for n in ("rule_based","semantic_v3","pre_hsv")}
}
report={}
for split,methods in folders.items():
    order_file=A/f"splits/{split}/pdf_manifest.jsonl"
    pdfs={r["source_file"] for r in read(order_file)}
    expected={k for k in ordered if new[k]["source_file"] in pdfs}
    official=REV/"sgstr_v1_0_rescore"/split
    report[split]={}
    for method,folder in methods.items():
        cfg=load(config_root/(method+".json"))
        dest=out/split/method
        dest.mkdir(parents=True)
        baseline=load(folder/"gold_evaluation_summary.json")
        manifest=load(folder/"manifest.json")
        assert all(manifest[k]==v for k,v in cfg.items())
        assert manifest["status"]=="INFERENCE_COMPLETE_NO_GOLD_ACCESS" and manifest["gold_accessed"] is False
        for n in ("manifest.json","decisions.jsonl","source_evidence.jsonl"):
            f=resolve(folder/n)
            shutil.copy2(f,dest/n)
            assert sha(dest/n)==sha(f)
        for k,f in [("chunks_sha256",chunks_file),("decisions_sha256",dest/"decisions.jsonl"),("source_evidence_sha256",dest/"source_evidence.jsonl")]:
            assert sha(f)==baseline["integrity"][k],(split,method,k)
        args=[sys.executable,str(B/"src/evaluation/evaluator.py"),"--benchmark-root",str(REV),"--chunking-root",str(chunks_file.parent),
            "--independent-pdf-root",str(A/"pdf"),"--include-pdf-manifest",str(order_file),"--run-dir",str(dest)]
        log=subprocess.run(args,check=True,capture_output=True)
        (dest/"evaluation_stdout.log").write_bytes(log.stdout)
        scored=load(dest/"gold_evaluation_summary.json")
        assert scored["integrity"]["gold_sha256"]==meta["corrected_gold_sha256"]
        report[split][method]={"path":relative(dest/"gold_evaluation_summary.json"),
            "original_gold_summary":relative(folder/"gold_evaluation_summary.json"),
            "original_gold_ps_em":baseline["chunk_level"]["final_accuracy"],"original_gold_vpm_em":baseline["value_mapping_level"]["rows_final_value_exact_rate"]}
    report[split]["sgstr"]={"path":relative(official/"gold_evaluation_summary.json")}
    main=indexed(read(official/"gold_evaluation_records.jsonl"),"chunk_id")
    summary=load(official/"gold_evaluation_summary.json")
    assert summary["integrity"]["gold_sha256"]==sha(revision)
    assert sha(official/"gold_evaluation_records.jsonl")==summary["integrity"]["evaluation_records_sha256"]
    for method,x in report[split].items():
        path=B/x["path"]
        evaluation=indexed(read(path.with_name("gold_evaluation_records.jsonl")),"chunk_id")
        assert evaluation.keys()==main.keys()==expected
        assert all([tuple(item) for item in e["gold_period_keys"]]==sets[k] for k,e in evaluation.items())
        published=[e for e in evaluation.values() if e["decision"]!="ABSTAIN"]
        n=len(evaluation)
        x.update(n=n,ps_em=sum(e["final_chunk_exact"] for e in evaluation.values())/n,
                 vpm_em=sum(e["final_value_exact"] for e in evaluation.values())/n,
                 corrected=sum(e["corrected_mismatch"] for e in evaluation.values()),
                 false_corrections=sum(e["false_correction"] for e in evaluation.values()),
                 published=len(published),wrong_publications=sum(not e["final_chunk_exact"] for e in published))
    report[split]["Extracted"]={
        "path":relative(official/"gold_evaluation_records.jsonl"),"n":len(main),
        "ps_em":sum(e["original_chunk_exact"] for e in main.values())/len(main),
        "vpm_em":sum(e["original_value_exact"] for e in main.values())/len(main)}
    report[split]["unverified_record_ids"]=sorted(expected&unverified)
report["dev"]["semantic_v3"]={"status":"MISSING_VERIFIABLE_PREDICTIONS",
    "historical_manifest":relative(R/"adaptation/dev/sgstr_semantic/manifest.json"),
    "required_config":load(config_root/"semantic_v3.json")}
write(P/"BASELINE_RESCORE.json",report)
write(P/"GOLD_REVISION_VERIFICATION.json",{"gold_revision_path":relative(revision),"gold_revision_sha256":sha(revision),
    "original_gold_sha256":sha(original),"change_log_sha256":sha(changes),"audit_sha256":sha(audit_file),
    "changed":len(observed),"changed_by_pdf":dict(Counter(h["pdf"] for h in history.values())),
    "all_approved_ordered_mapping_checked":len(ordered),"rescored_period_sets_match_ordered_mapping":True,
    "unverified_literal_header_mappings_by_audit":coverage,"additional_grouped_values":sorted(grouped),
    "adaptation_unverified_unique_records":len(unverified)})
assert sha(original)==meta["source_sha256"] and all(sha(REL/n)==h for n,h in release_hashes.items())
for split in folders:
    for name,x in report[split].items():
        if isinstance(x,dict) and "ps_em" in x:
            print(split,name,round(x["ps_em"]*100,4),round(x["vpm_em"]*100,4),x.get("wrong_publications"))
    print("unverified rows", len(report[split]["unverified_record_ids"]))
