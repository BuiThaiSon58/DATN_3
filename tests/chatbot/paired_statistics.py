"""Paired analysis of the published research metrics, without re-scoring."""
from pathlib import Path
import csv
import json
import numpy as np
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[2]
source = ROOT / "results/rq1_rq2/final-official-20261224"
out = ROOT / "results/chatbot/final_acceptance"
out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(20261224)
results = []
def analyze(rq, mode, view, per_query, cols, population=None):
    for ranker in ("hard", "soft"):
        before = {(r["query_id"], r["k"]): r for r in per_query[ranker+"_off"]}
        after = {(r["query_id"], r["k"]): r for r in per_query[ranker+"_on"]}
        assert before.keys() == after.keys()
        for k in (1,5,10,20,30):
            keys = sorted(x for x in before if x[1]==k and (population is None or x[0] in population))
            for metric in cols:
                delta = np.array([after[x][metric]-before[x][metric] for x in keys])
                pos,neg = int(sum(delta>1e-12)),int(sum(delta< -1e-12))
                boot = delta[rng.integers(0,len(delta),size=(20000,len(delta)))].mean(axis=1)
                lo,hi=np.quantile(boot,[.025,.975])
                row=dict(rq=rq,mode=mode,population=view,ranker=ranker,k=k,metric=metric,n=len(delta),
                         delta=float(delta.mean()),ci95_low=float(lo),ci95_high=float(hi),
                         improved=pos,tied=len(delta)-pos-neg,regressed=neg,
                         mcnemar_exact=float(binomtest(pos,pos+neg).pvalue) if pos+neg and ("sufficiency" in metric or "hit" in metric) else (1.0 if "sufficiency" in metric or "hit" in metric else None))
                results.append(row)
a,b=[json.loads((source/f"RQ{i}_METRICS.json").read_text()) for i in (1,2)]
assert a["status"]==b["status"]=="OFFICIAL_FROZEN_TOP100"
for view in ("all_queries","candidate_conditional"):
    analyze("RQ1","relevance",view,a["per_query"],("known_hit","known_recall","known_ndcg","known_rr"),set(a["population"][view]))
for mode in ("representation","usable_confirmed"):
    per={m:r["per_query_metrics"] for m,r in b[mode].items()}
    prefix="usable_" if mode=="usable_confirmed" else ""
    analyze("RQ2",mode,"ALL_ELIGIBLE",per,(prefix+"coverage_at_k",prefix+"sufficiency_at_k"))
with (out/"paired_statistics.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
(out/"temporal_recovery.json").write_text(json.dumps(b["confirmed_temporal_claims"],indent=2),encoding="utf8")
print(len(results),"paired comparisons")
