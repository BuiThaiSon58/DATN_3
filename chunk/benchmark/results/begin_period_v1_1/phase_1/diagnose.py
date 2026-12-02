import hashlib, importlib.util, json, sys, tarfile
from collections import Counter
from pathlib import Path
out=Path(__file__).resolve().parent
bench=out.parents[2]
release=bench/"releases/v1.0"
archive=release/"sgstr_source.tar.gz"
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def rows(p):return [json.loads(l) for l in p.open(encoding="utf-8-sig") if l.strip()]
def save(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
for l in (release/"checksums.sha256").read_text().splitlines():
 h,n=l.split()
 assert sha((release/n).read_bytes())==h,n
m=load(release/"freeze_manifest.json")
snap=out/"snapshot_v1_0"
with tarfile.open(archive) as t:
 members={x.name:x for x in t.getmembers() if x.isfile()}
 assert set(members)==set(m["archived_file_sha256"])
 for n,h in m["archived_file_sha256"].items():assert sha(t.extractfile(members[n]).read())==h,n
 t.extractall(snap,filter="data")
sys.dont_write_bytecode=True
source=snap/"chunk/benchmark/src/sgstr/temporal_pipeline.py"
sys.path.insert(0,str(snap/"chunk/benchmark/src"))
spec=importlib.util.spec_from_file_location("frozen_temporal",source)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
analysis=bench/"results/sgstr_v1_0_analysis_20261128"
inputs=load(analysis/"input_sources.json")
profile=load(analysis/"record_analysis.json")
supp=load(analysis/"supplemental_analysis.json")
details={}
cohort=[]
def period(p):
 if not p:return None
 if p.get("type")=="POINT_IN_TIME":return ["POINT_IN_TIME",p.get("date")]
 if p.get("type")=="RANGE":return ["RANGE",p.get("start"),p.get("end")]
 return None
for split,paths in inputs.items():
 dataset=bench/"data"/("development" if split=="Development" else "adaptation")
 chunks={r["chunk_id"]:r for r in rows(dataset/"chunks/chunks_clean.jsonl")}
 gg=rows(dataset/"gold/value_period_gold.jsonl")
 gold_id={r.get("chunk_id") or r.get("record_id"):r for r in gg}
 es={r["chunk_id"]:r for r in rows(bench/Path(paths[1]))}
 all_dec={r["chunk_id"]:r for r in rows(bench/Path(paths[0]))}
 for k,d in all_dec.items():
  e=es[k];c=chunks[k]
  t=e["e2"].get("temporal_resolution_audit") or {}
  hs={h["value_index"]:h for h in t.get("hypotheses",[]) if h.get("relative_semantic")=="BEGIN_PERIOD"}
  vs=c["context"].get("values") or []
  indexes=set(hs)|{i for i,v in enumerate(vs) if v.get("period_label")=="RELATIVE:BEGIN_PERIOD"}
  g=gold_id.get(k) or gold_id.get(d.get("record_id")) or {}
  gm={m["value_index"]:period(m["canonical_period"]) for m in g.get("gold_value_period_mappings",[]) if m.get("canonical_period")}
  for i in sorted(indexes):
   h=hs.get(i,{})
   cp=h.get("candidate_period") or {}; pk=period(cp)
   match=None if i not in gm or not pk else pk==gm[i]
   status=h.get("resolution_status") or "NO_BEGIN_PERIOD_HYPOTHESIS"
   cohort.append(dict(split=split,chunk_id=k,value_index=i,pdf=c["source_file"],page=c["page"],
        row_label=c["context"].get("row_label"), trace=i in hs,source_header=(vs[i].get("raw_temporal_header") if i<len(vs) else None),
        resolution_status=status,rule=cp.get("resolution_rule"),period=pk,gold=gm.get(i),correct=match,decision=d["decision"],
        annotation_status=g.get("annotation_status")))
 if split=="Adaptation test":
  for r in supp["date_conflicts"]:
   k=r["chunk_id"]; c=chunks[k]; doc=c["document_id"]
   if doc not in details:
    pdf=dataset/"pdf"/c["source_file"]
    cache=dataset/"chunks/ocr_cache"/doc
    base=c["document_metadata"]["reporting_period_detail"]
    ctx=mod.load_document_temporal_context(pdf,"independent",doc,base,ocr_cache_dir=cache)
    details[doc]=dict(pdf=c["source_file"],pdf_sha256=sha(pdf.read_bytes()),ocr_sha256={f.name:sha(f.read_bytes()) for f in sorted(cache.glob("p*.json"))},base=base,context=ctx,records=[])
   d=details[doc]; cand=d["context"]["temporal_evidence_candidates"]
   eligible=[j for j,x in enumerate(cand) if x.get("semantic_role")=="COMPARATIVE_AS_OF_DATE" and x.get("applies_to_statement_section")=="FINANCIAL_POSITION" and x.get("scope_status") in {"STATEMENT_SCOPED","PAGE_SCOPED"} and x.get("date")]
   t=es[k]["e2"]["temporal_resolution_audit"]
   hs=[h for h in t["hypotheses"] if h.get("relative_semantic")=="BEGIN_PERIOD"]
   assert hs and all(h["resolution_status"]=="TABLE_AS_OF_DATE_CONFLICT" for h in hs)
   dates=sorted({cand[i]["date"] for i in eligible});assert len(dates)>1
   d["records"].append(dict(chunk_id=k,target_page=c["page"],target_label=c["context"].get("row_label"),
        target_table=es[k]["e1"].get("table_region"),target_statement=t["source_statement_section"],
        target_columns=[dict(value_index=h["value_index"],column_evidence=[x for x in h.get("temporal_evidence_context",{}).get("evidence_items",[]) if x.get("kind")=="CHILD_HEADER"]) for h in hs],
        v1_eligible_indices=eligible,conflict_dates=dates,gold_period_keys=r["gold"]))
save(out/"BEGIN_PERIOD_DIAGNOSTIC.json",details)
with (out/"BEGIN_PERIOD_COHORT.jsonl").open("w",encoding="utf8") as f:
 for r in cohort:f.write(json.dumps(r,ensure_ascii=False)+"\n")
for c,d in details.items():
 print(c,len(d["records"]),d["context"].get("opening_balance_date"),d["context"].get("opening_balance_status"))
 for x in d["context"]["temporal_evidence_candidates"]:
  print(x.get("date"),x.get("source_page"),x.get("scope_resolution_rule"),ascii(x.get("scope_evidence_text",""))[:550])
print(Counter((r["split"],r["resolution_status"],r["rule"],r["correct"],r["annotation_status"]) for r in cohort))
