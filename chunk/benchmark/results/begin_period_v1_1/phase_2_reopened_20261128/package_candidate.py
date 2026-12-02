from pathlib import Path
import difflib,hashlib,importlib.metadata,json,tarfile,sys
root=Path(__file__).resolve().parent
b=root.parents[2]
release=b/"releases/v1.0"
phase1=root.parent/"phase_1"
snapshot=phase1/"snapshot_v1_0"
candidate=root/"candidate_source_final"
amend=root.parent/"phase_1_amendment_reopening_20261128"
def load(f):return json.loads(f.read_text(encoding="utf-8-sig"))
def sha(f):
 with f.open("rb") as s:return hashlib.file_digest(s,"sha256").hexdigest()
def write(p,data):
 with p.open("x",encoding="utf8") as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n")
v1=load(release/"freeze_manifest.json")
assert all(sha(snapshot/n)==h for n,h in v1["archived_file_sha256"].items())
base="chunk/benchmark/src/sgstr/temporal_pipeline.py"
old=(snapshot/base).read_text(encoding="utf8").splitlines(keepends=True)
new=(candidate/"temporal_pipeline.py").read_text(encoding="utf8").splitlines(keepends=True)
(root/"implementation.patch").write_text("".join(difflib.unified_diff(old,new,fromfile="v1.0/"+base,tofile="v1.1/"+base)),encoding="utf8")
for n in ("sgstr","pre_hsv","semantic_v3"):
 p=root/"candidate_configs";p.mkdir(exist_ok=True)
 ref=load(b/"configs/methods"/(n+".json"))
 write(p/(n+".json"),{**ref,"begin_period_implementation":"source_scoped_v1_1_candidate"})
names=["PyMuPDF","pdfplumber","pytesseract","Pillow","pytest","opencv-python","numpy","pydantic"]
deps={n:importlib.metadata.version(n) for n in names if any(d.metadata.get("Name","").lower()==n.lower() for d in importlib.metadata.distributions())}
write(root/"dependencies.json",{"python":sys.version,"packages":deps})
archive=root/"sgstr_v1_1_candidate_source.tar.gz"
overrides={base:candidate/"temporal_pipeline.py","chunk/benchmark/src/sgstr/begin_period.py":candidate/"begin_period.py"}
with tarfile.open(archive,"x:gz") as t:
 for n in sorted(set(v1["archived_file_sha256"])|set(overrides)):
  t.add(overrides.get(n,snapshot/n),arcname=n)
 for f in sorted((root/"candidate_tests_final").glob("*.py")):t.add(f,arcname="candidate_tests_final/"+f.name)
 for f in sorted(candidate.glob("*.py")):t.add(f,arcname="candidate_source_final/"+f.name)
 for f in sorted((root/"candidate_configs").glob("*.json")):t.add(f,arcname="candidate_configs/"+f.name)
with tarfile.open(archive) as t:
 for n,h in v1["archived_file_sha256"].items():
  f=t.extractfile(n)
  assert hashlib.sha256(f.read()).hexdigest()==(sha(overrides[n]) if n in overrides else h),n
ad=root/"reference_v1_0/adaptation_dev/semantic_v3_predictions"
m=load(ad/"manifest.json")
cfg=load(b/"configs/methods/semantic_v3.json")
assert all(m[k]==v for k,v in cfg.items()) and m["records"]==1936 and m["gold_accessed"] is False and m["query_accessed"] is False
assert m["chunks_sha256"]==sha(b/"data/adaptation/chunks/chunks_clean.jsonl")
for n in ("decisions","source_evidence","page_processing"):assert sha(ad/(n+".jsonl"))==m[n+"_sha256"]
write(root/"BASELINE_INFERENCE_MANIFEST.json",{"status":"INFERENCE_COMPLETE_NO_GOLD_ACCESS","dataset":"adaptation_dev","method":"semantic_v3_v1_0",
 "configuration":cfg,"records":m["records"],"pages":m["pages"],"artifact_sha256":{f.relative_to(root).as_posix():sha(f) for f in ad.iterdir() if f.is_file()},
 "release_sha256":sha(release/"sgstr_source.tar.gz"),"pdf_subset_sha256":sha(b/"data/adaptation/splits/dev/pdf_manifest.jsonl")})
