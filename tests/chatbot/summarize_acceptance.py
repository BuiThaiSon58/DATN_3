import csv, json, hashlib, statistics, math
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path("results/chatbot/final_acceptance")
def read(name):
    return json.loads((root/name).read_text(encoding="utf8"))
def rows(name):
    return [json.loads(s) for s in (root/name).read_text(encoding="utf8").splitlines()]
def save(name, data):
    (root/name).write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
def ratio(values):
    values = [v for v in values if v is not None]
    return dict(passed=sum(values), total=len(values))
def timing(values):
    values = sorted(x for x in values if x is not None)
    return dict(n=len(values), mean_ms=statistics.mean(values) if values else None,
                median_ms=statistics.median(values) if values else None,
                p95_ms=values[math.ceil(len(values)*.95)-1] if len(values)>=20 else None)
summary, latency = {}, {}
for name in ("demo-off","demo-on","demo-off-after-fix","demo-on-after-fix","ollama-off","ollama-on","ollama-off-retry","ollama-on-retry"):
    cases = rows(name+".jsonl")
    structured = [x for x in cases if x.get("strict") is not None and "checks" in x]
    metrics = {key:ratio(v for x in structured for v in x["checks"].get(key, []))
               for key in ("numerical","temporal","unit","scope","citation")}
    metrics.update({key:ratio(x.get(key) for x in cases) for key in ("strict","calculation","completeness","abstention")})
    summary[name] = dict(cases=len(cases), metrics=metrics, stages=dict(Counter(x["classification"] for x in cases)),
                         provider_calls=sum(bool(x["model_calls"]) for x in cases))
    latency[name] = {"service":timing(x["latency_ms"] for x in cases if not x["error"]),
                     "first_visible_content":timing(x["first_content_ms"] for x in cases if not x["error"])}
audit=read("retrieval_audit.json")
for name,items in audit.items():
    latency["retrieval-"+name]=timing(r["latency_ms"] for r in items)
latency["multiturn_api"]=timing(t.get("latency_ms") for r in read("multiturn_results.json") for t in r["turns"])
summary["multiturn"]=ratio(r["passed"] for r in read("multiturn_results.json"))
summary["on_off_retrieval"]={
    "ordered_selection_changed":sum(a["selected"]!=b["selected"] for a,b in zip(audit["False"],audit["True"])),
    "membership_changed":sum(set(a["selected"])!=set(b["selected"]) for a,b in zip(audit["False"],audit["True"])),
    "top5_ranked_changed":sum(a["top5_ranked"]!=b["top5_ranked"] for a,b in zip(audit["False"],audit["True"])),
    "unit_outcomes_changed":sum(a["units"]!=b["units"] for a,b in zip(audit["False"],audit["True"]))}
save("metric_summary.json",summary)
save("latency_statistics.json",latency)
with (root/"answer_metrics.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f);w.writerow(["run","metric","passed","applicable"])
    for name,entry in summary.items():
        for key,v in entry.get("metrics",{}).items():w.writerow([name,key,v["passed"],v["total"]])
fig,ax=plt.subplots(figsize=(9,4.4),layout="constrained")
keys=["numerical","temporal","unit","scope","citation","calculation","strict"]
for j,name in enumerate(("demo-off","demo-on")):
    m=summary[name]["metrics"]
    ax.bar([i+(j-.5)*.36 for i in range(len(keys))],[100*m[k]["passed"]/m[k]["total"] for k in keys],.36,label=("SG-STR OFF","SG-STR ON")[j],color=("#677785","#2563a0")[j])
ax.set(xticks=range(len(keys)),xticklabels=["Số liệu","Kỳ","Đơn vị","Phạm vi","Trích dẫn","Tính toán","Toàn lượt"],ylabel="Tỷ lệ đạt (%)",ylim=(0,105),title="Chatbot Demo · Bộ chấm tự động trước sửa")
ax.legend(frameon=False);ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
fig.savefig(root/"chatbot_off_on.png",dpi=200)
plt.close(fig)
base=Path("results/rq1_rq2/final-official-20261224")
inputs=[Path(x) for x in ("data/gold/rq1/final_top100/manifest.json","data/gold/rq2/manifest.json","data/chunks/chunks.jsonl","data/gold/rq1/query_candidates_top100.jsonl","results/rq2/frozen-gold-20261224/chunks_sgstr_on.jsonl")] + [base/f"RQ{i}_METRICS.json" for i in (1,2)]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
save("acceptance_manifest.json",dict(status="PARTIAL_ACCEPTANCE",seed=20261224,
    bootstrap_repetitions=20000,configuration={"provider_demo":"rule_or_excerpt","llm_provider":"ollama","model":"qwen3:4b-q4_K_M","temperature":0,"web":"off","model_budget":"provider default","timeouts_seconds":[18,120],"answer_mode":"adaptive default","retrieval_audit_top_k":5},
    inputs_sha256={p.as_posix():sha(p) for p in inputs},
    outputs_sha256={f.name:sha(f) for f in sorted(root.iterdir()) if f.is_file() and f.name!="acceptance_manifest.json"}))
print(summary["on_off_retrieval"])
