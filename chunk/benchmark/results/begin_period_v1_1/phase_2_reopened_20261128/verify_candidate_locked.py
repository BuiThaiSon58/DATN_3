import hashlib,json,subprocess,tarfile,sys
from pathlib import Path
from collections import Counter
p=Path(__file__).resolve().parent
b=p.parents[2]
r=b/"results"
phase1=p.parent/"phase_1"
amend=p.parent/"phase_1_amendment_reopening_20261128"
runtime=b.parents[1]/".sgstr_bp11_runtime"
def read(f):
    return [json.loads(l) for l in f.read_bytes().splitlines() if l.strip()]
def load(f):return json.loads(f.read_text(encoding="utf-8-sig"))
def sha(f):
    with f.open("rb") as s:return hashlib.file_digest(s,"sha256").hexdigest()
report_dir=p/"locked_regression"
report_dir.mkdir(exist_ok=False)
def dump(f,x):
    with (report_dir/f).open("x",encoding="utf8") as s:json.dump(x,s,ensure_ascii=False,indent=2);s.write("\n")
def write_lines(f,xs):
    with (report_dir/f).open("x",encoding="utf8") as s:
        for x in xs:s.write(json.dumps(x,ensure_ascii=False)+"\n")
def index(rs):
    out={r["chunk_id"]:r for r in rs}
    assert len(out)==len(rs)
    return out
def hypotheses(e):
    return {h["value_index"]:h for h in (e["e2"].get("temporal_resolution_audit") or {}).get("hypotheses",[])}
def stable_period(h):
    return {key:h.get(key) for key in ("relative_semantic","resolution_status","candidate_period","temporal_evidence_context")}
def periods_only(e):
    return [(i,ordinal,[(v.get("type"),v.get("date"),v.get("start"),v.get("end")) if v else None for v in (proposed,published)])
            for i,ordinal,proposed,published in ordered(e)]
def ordered(e):
    return [(x.get("value_index"),x.get("source_column_ordinal"),x.get("period"),x.get("published_period"))
            for x in e["e2"].get("alignment_evidence") or []]
refs={
"development":r/"development/sgstr_v1_0_official_20261128",
"adaptation_dev":r/"adaptation/dev/sgstr_v1_0_recheck_20261126",
"adaptation_test":r/"adaptation/test/sgstr_main_verified_c8"}
allow={(x["chunk_id"],x["value_index"]) for x in read(amend/"EXPECTED_EVIDENCE_ABSTENTION_COHORT.jsonl")}
protected={(x["chunk_id"],x["value_index"]):x["period"] for x in read(phase1/"BEGIN_PERIOD_COHORT.jsonl")
           if x["split"]=="Development" and x["correct"] is True and (x["chunk_id"],x["value_index"]) not in allow}
assert len(allow)==6 and len(protected)==23
cfg=load(b/"configs/methods/sgstr.json")
changed=[]; unexpected=[]; check=[]; counts={}; traces=0; atomic_checked=0
for split,ref in refs.items():
    dest=p/"predictions_locked"/split/"sgstr"
    if not (dest/"manifest.json").is_file():
        unexpected.append({"split":split,"issue":"INFERENCE_INCOMPLETE"});continue
    od=index(read(ref/"decisions.jsonl")); oe=index(read(ref/"source_evidence.jsonl"))
    nd=index(read(dest/"decisions.jsonl")); ne=index(read(dest/"source_evidence.jsonl"))
    assert od.keys()==oe.keys()==nd.keys()==ne.keys()
    counts[split]=dict(input_and_output_records=len(nd),begin_period_rows=0,changed_rows=0)
    for k,d in nd.items():
        a=od[k]; x=oe[k]; y=ne[k]; before=hypotheses(x); after=hypotheses(y)
        bp={i for h in (before,after) for i,z in h.items() if z.get("relative_semantic")=="BEGIN_PERIOD"}
        issue=[]
        if x["e1"]!=y["e1"]:issue.append("SRL_CHANGED")
        if not bp:
            if a!=d or x!=y:issue.append("OUTSIDE_BEGIN_PERIOD")
        else:
            counts[split]["begin_period_rows"]+=1
            for i in sorted(before.keys()&after.keys()-bp):
                if stable_period(before[i])!=stable_period(after[i]):issue.append(f"OTHER_HYPOTHESIS_CHANGED:{i}")
            for i,h in after.items():
                if i not in bp:continue
                t=h.get("begin_period_evidence_trace")
                if not t:
                    issue.append(f"TRACE_MISSING:{i}");continue
                traces+=1
                required={"target_context","header_evidence","candidate_evidence","accepted_evidence","rejected_evidence",
                          "unverified_evidence","eligible_dates","conflict_dates","selected_date","resolution_rule","resolution_status","abstain_reason"}
                if not required<=t.keys() or h["resolution_status"]!=t["resolution_status"] or not t["target_context"].get("source_file") or any("semantic_role_status" not in e for e in t["candidate_evidence"]):issue.append(f"INVALID_TRACE:{i}")
                if t["selected_date"] is None:
                    atomic_checked+=1
                    if d["decision"]!="ABSTAIN" or any(v[3] is not None for v in ordered(y)):issue.append(f"ATOMIC_ABSTAIN_FAILED:{i}")
                if split=="development" and (k,i) in allow:
                    good=t["selected_date"] is None and d["decision"]=="ABSTAIN" and t["abstain_reason"] in {
                        "BEGIN_PERIOD_APPLICABILITY_UNVERIFIED","COMPARATIVE_AS_OF_DATE_MISSING"}
                    check.append(dict(chunk_id=k,value_index=i,fixture="BP20",passed=good,selected_date=t["selected_date"],decision=d["decision"],reason=t["abstain_reason"]))
                if split=="development" and (k,i) in protected:
                    good=(["POINT_IN_TIME",t["selected_date"]]==protected[k,i] and d["decision"]==a["decision"]
                          and d["final_period_keys"]==a["final_period_keys"] and periods_only(x)==periods_only(y))
                    check.append(dict(chunk_id=k,value_index=i,fixture="BP13",passed=good,selected_date=t["selected_date"],decision=d["decision"],reason=t["abstain_reason"]))
        if a!=d or ordered(x)!=ordered(y) or before!=after:
            counts[split]["changed_rows"]+=1
            changed.append(dict(split=split,chunk_id=k,begin_period_indexes=sorted(bp),before_decision=a["decision"],after_decision=d["decision"],
                before_periods=a["final_period_keys"],after_periods=d["final_period_keys"],before_values=ordered(x),after_values=ordered(y),
                non_begin_period_hypotheses_newly_reached=sorted(after.keys()-before.keys()-bp),
                non_begin_period_hypotheses_not_reached=sorted(before.keys()-after.keys()-bp)))
        if issue:unexpected.append(dict(split=split,chunk_id=k,issues=issue))
assert len(check)<=29
fail=[x for x in check if not x["passed"]]
if len(check)!=29:unexpected.append({"issue":"MISSING_PROTECTED_FIXTURE_TRACE","count":29-len(check)})
for f in fail:unexpected.append({"issue":"REQUIRED_FIXTURE_REGRESSION",**f})
write_lines("CHANGED_RECORDS.jsonl",changed)
write_lines("UNEXPECTED_CHANGES.jsonl",unexpected)
dump("FIXTURE_VERIFICATION_REPORT.json",{"record_checks":check,"failed":len(fail),"not_reached":29-len(check),"gold_evaluation_run":False})
dump("REGRESSION_REPORT.json",dict(runs=counts,changed_records=len(changed),unexpected_changes=len(unexpected),
    begin_period_traces=traces,atomic_abstentions_checked=atomic_checked,fixture_failures=len(fail),allowed_cohort_not_used_in_inference=True))
for split in counts: print(split,counts[split])
print("trace, atomic, changed, unexpected, failed",traces,atomic_checked,len(changed),len(unexpected),len(fail))
print("issues",Counter(i for x in unexpected for i in x.get("issues",[x.get("issue")])))
for x in fail[:25]:print(x)

