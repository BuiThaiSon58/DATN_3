from pathlib import Path
import json,hashlib,collections,sys
D=Path('output/sgstr_thesis')
R=Path('results/chatbot/revision')
O=Path('results/rq1_rq2/final-official-20261224')
C=Path('chunk/benchmark/data/final_test')
F=Path('results/chatbot/final_acceptance')
A=Path('results/chatbot/experimental-release')
def j(f):return json.loads(f.read_text('utf8'))
def l(f):return list(map(json.loads,f.read_text('utf8').splitlines()))
def sha(f):return hashlib.file_digest(f.open('rb'),'sha256').hexdigest()
def save(f,o):f.write_text(json.dumps(o,indent=2,ensure_ascii=False),'utf8')
work=D/'v2_audit'

import re, pymupdf as fitz
from docx import Document
from urllib.parse import unquote
v1,v2=[Document(next(D.glob('*HOP_v'+k+'.docx'))) for k in '12']
pdf=fitz.open(next(D.glob('*HOP_v2.pdf')))
formulas=lambda d:[p.text for p in d.paragraphs if re.search(r'\(\d+\.\d+\)\s*$',p.text)]
assert len(formulas(v2))==10 and formulas(v1)==formulas(v2)
toc=[p.text for p in v2.paragraphs[57:245] if '\t' in p.text]
start=next(p.number for p in pdf if 'CHƯƠNG 1. MỞ ĐẦU' in ' '.join(p.get_text().split()) and p.number>13)
links=[link['page']-start+1 for p in pdf if p.number<start for link in p.get_links() if link.get('kind')==1]
assert [int(p.split('\t')[-1]) for p in toc]==links
for i in range(start,len(pdf)):
 assert pdf[i].get_text().strip().split()[0]==str(i-start+1),i
for n in [5,6]:
 p=next(t for t in toc if t.startswith('CHƯƠNG '+str(n)))
 assert 'CHƯƠNG '+str(n) in ' '.join(pdf[start+int(p.split('\t')[-1])-1].get_text().split())
a,b=[j(O/f'RQ{i}_METRICS.json') for i in [1,2]]
firms={q['query_id']:q['gold_query_provenance']['company'] for q in l(Path('data/queries/queries.jsonl'))}
counts=collections.Counter(firms[r['query_id']] for r in b['usable_confirmed']['soft_on']['per_query_metrics'] if r['k']==5)
for row in v2.tables[21].rows[1:]:
 cells=[c.text for c in row.cells]
 x=next(x for x in b['usable_confirmed'][cells[0].lower().replace(' ','_')]['aggregate_metrics'] if x['k']==5 and x['population']=='ALL_ELIGIBLE')
 assert cells[2]==f"{x['usable_sufficiency_rate_at_k']:.2%}".replace('.',',')
for row in v2.tables[22].rows[1:4]:
 k,n,off,on=[c.text for c in row.cells]
 m=j(work/'checks.json')['firms']
 assert [int(n),int(off),int(on)]==[counts[k],m['soft_off'][k],m['soft_on'][k]]
for col,f in enumerate([F/'demo-on.jsonl',R/'final/demo-off.jsonl',R/'final/demo-on.jsonl'],1):
 rows=[x for x in l(f) if x['strict'] is not None]
 for i,rs in enumerate([rows,[x for x in rows if 'abstention' not in x],[x for x in rows if 'abstention' in x],[x for x in rows if x['category']=='quarter_ytd']],1):
  actual=f"{sum(x['strict'] for x in rs)}/{len(rs)}"
  assert v2.tables[23].cell(i,col).text==actual,(col,i,actual)
dev={}
for f in (work/'development').glob('*.jsonl'):
 ev=f.stem=='evidence'
 path=R/'final'/('adaptive' if ev else '.')/f.name
 keys=['id','units','selected','status'] if ev else ['case_id','strict','classification','answer','model_calls']
 rr=l(f)
 assert len(rr)==(81 if ev else 82)
 assert all(x[k]==y[k] for x,y in zip(rr,l(path),strict=True) for k in keys)
 dev[f.name]={'matching':len(rr),'fields':keys}
manifest=j(A/'MANIFEST.json')
for record in [manifest['run_inputs'],manifest['source_reference_only'],manifest['pdf_present_at_review'],*(v['files'] for v in manifest['groups'].values()),j(R/'checksums.json')]:
 for f,h in record.items():assert sha(Path(f))==h,f
files=[Path('README.md'),*[Path('docs')/(k+'.md') for k in ('DEMO','CURRENT_STATE','INSTALLATION','EXPERIMENTS')],*A.glob('*.md'),D/'FINAL_REVISION_REPORT.md',D/'CHATBOT_REPORT_RESTRUCTURE.md']
checked=0
paths=[]
for f in files:
 if not f.exists():continue
 for url in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
  if url.startswith(('http','mailto')):continue
  key,_,anchor=unquote(url).partition('#')
  dest=f.parent/key if key else f
  paths.append((dest,f,url))
  if anchor:
   s=dest.read_text('utf8')
   assert 'id="'+anchor+'"' in s or any(t.lstrip('# ').lower().replace(' ','-')==anchor for t in s.splitlines() if t.startswith('#')),(f,url)
  checked+=1
summary=dict(pages=len(pdf),bookmarked_entries=len(links),formula_identity=len(formulas(v2)),company_population=counts,development=dev,local_links=checked)
print(summary)
save(work/'handoff.json',summary)
for dest,f,url in paths:
 assert dest.exists(),(str(f),url)
if all(p.exists() for p in files):
 files+=[A/'MANIFEST.json',*D.glob('*HOP_v2.*'),*work.glob('*.py'),*work.glob('*.json'),*work.glob('*.xml'),*work.glob('*.zip'),*work.glob('*.png'),*work.glob('development/*.jsonl'),work/'final_replay/REPLAY_VALIDATION.json',*work.glob('rq_replay/*METRICS.json')]
 (D/'SHA256SUMS_v2.txt').write_text(''.join(f'{sha(p)}  {p.as_posix()}\n' for p in sorted(files)),encoding='utf8')

