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
import itertools, subprocess, csv, xml.etree.ElementTree as ET
import numpy as np
from docx import Document
from collections import Counter
from statistics import mean
from scipy.stats import binomtest
doc=Document(next(D.glob('*HOP_v2.docx'),next(D.glob('*HOP_v1.docx'))))
tab=lambda n:[[c.text for c in row.cells] for row in doc.tables[n].rows][1:]
pct=lambda v:f'{v:.2f}%'.replace('.',',')
data={}
rep=j(work/'final_replay/REPLAY_VALIDATION.json')
assert rep['status']=='LOCAL_SCORING_REPLAY_MATCH'
ag=rep['aggregate_metrics']
for row,ps,vp in zip(tab(15),ag[::2],ag[1::2],strict=True):
 assert row[1:]==[pct(ps['micro_pct']),pct(vp['micro_pct']),pct(ps['precision_pct']) if ps['precision_pct'] else 'KAD',pct(ps['coverage_pct'])],row
records=l(work/'final_replay/sgstr_v1_1/gold_evaluation_records.jsonl')
dec=Counter(r['decision'] for r in records)
assert dec=={'ABSTAIN':2493,'KEEP_VERIFIED':596,'RECONCILE':532}
assert [sum(r['decision']=='RECONCILE' and not r[k] for r in records) for k in ('final_chunk_exact','final_value_exact')]==[46,48]
fm=j(next(C.glob('freeze/*MANIFEST.json')))
data['Final']=dict(counts=dec,metrics=ag,files=len(list((C/'pdf').glob('*.pdf'))),pdf_sha256_ok=sum((C/'pdf'/k).exists() and sha(C/'pdf'/k)==v['sha256'] for k,v in fm['pdf_sha256'].items()),gold_match=sha(C/'gold/value_period_gold.jsonl')==sha(work/'kit/inputs/gold/value_period_gold.jsonl'))
g=Path('data/gold')
one=l(g/'rq1/final_top100/candidate_annotations.jsonl')
assert len(set((r['query_id'],r['chunk_id']) for r in one))==8700 and Counter(r['relevance'] for r in one)=={0:8581,1:119}
assert len(set(r['query_id'] for r in one if r['relevance']))==75
two=l(g/'rq2/pair_labels.jsonl')
assert len({(r['query_id'],r['unit_id'],r['chunk_id']) for r in two})==6482
assert Counter(r['label'] for r in two)=={'FULL':92,'PARTIAL':165,'NONE':6225}
assert sum(r['source_eligible'] for r in l(g/'rq2/temporal_source.jsonl'))==17
units=l(g/'rq2/unit_support.jsonl')
assert len(units)==155 and sum(len(r['human_support_sets']) for r in units)==131
def evidence(dir):
 rs=l(R/dir/'evidence.jsonl')
 assert len(rs)==81
 return {r['id']:r for r in rs}
e={k:evidence(k) for k in ['off','top5','no_facts','final/adaptive']}
a=e['final/adaptive']
data['groups']={k:[sum(r['status']=='covered' for r in v.values()),sum(sum(r['units'].values()) for r in v.values())] for k,v in e.items()}
data['changes']={q:r['status'] for q,r in a.items() if e['top5'][q]['status']!=r['status']}
oracle={}
for q,r in a.items():
 opts=[u['human_support_sets'] for u in units if u['query_id']==q]
 assert len(opts)==len(r['units'])>0
 for rows in e.values():
  assert (rows[q]['status']=='covered')==all(any(set(gr)<=set(rows[q]['selected']) for gr in op) for op in opts)
 oracle[q]=min((len(set().union(*x)) for x in itertools.product(*opts)),default=None)
data['oracle']=Counter(oracle.values())
for i in [1,2]:
 f=f'RQ{i}_METRICS.json'
 assert j(O/f)==j(work/'rq_replay'/f)
a,b=[j(O/f'RQ{i}_METRICS.json') for i in (1,2)]
companies={r['query_id']:r['gold_query_provenance']['company'] for r in l(Path('data/queries/queries.jsonl'))}
data['firms']={}
for row,row2 in zip(tab(20),tab(21),strict=True):
 m=row[0].lower().replace(' ','_')
 left=[x for x in a['per_query'][m] if x['k']==5]
 right=[x for x in b['usable_confirmed'][m]['per_query_metrics'] if x['k']==5]
 assert len(left)==87 and len(right)==81
 assert [pct(100*mean(x['known_'+k] for x in left)) for k in ('recall','ndcg','rr')]==row[1:]
 assert [pct(100*mean(x['usable_'+k+'_at_k'] for x in right)) for k in ('coverage','sufficiency')]==row2[1:3]
 hits=[x['query_id'] for x in right if x['usable_sufficiency_at_k']]
 assert row2[-1]==f'{len(hits)}/81'
 data['firms'][m]=Counter(companies[q] for q in hits)
 if m=='soft_off':before=set(hits)
 if m=='soft_on':data['improved']=sorted(set(hits)-before)
# Preserve the exact draw order of the published paired study.
rng=np.random.default_rng(20261224)
with (F/'paired_statistics.csv').open(encoding='utf-8-sig') as f:stats=list(csv.DictReader(f))
for row in stats:
 mode=row['mode']
 cols=a['per_query'] if mode=='relevance' else {m:v['per_query_metrics'] for m,v in b[mode].items()}
 def vector(suffix):
  return {r['query_id']:r[row['metric']] for r in cols[row['ranker']+suffix] if r['k']==int(row['k']) and (mode!='relevance' or r['query_id'] in a['population'][row['population']])}
 off,on=vector('_off'),vector('_on')
 assert off.keys()==on.keys()
 delta=np.array([on[q]-off[q] for q in sorted(on)])
 lo,hi=np.quantile(delta[rng.integers(0,len(delta),size=(20000,len(delta)))].mean(axis=1),[.025,.975])
 assert np.allclose([delta.mean(),lo,hi],[float(row[k]) for k in ('delta','ci95_low','ci95_high')],atol=1e-12,rtol=0)
 pos,neg=int(sum(delta>1e-12)),int(sum(delta< -1e-12))
 if row['mcnemar_exact']:assert float(row['mcnemar_exact'])==(binomtest(pos,pos+neg).pvalue if pos+neg else 1)
data['paired_rows']=len(stats)
cases={x['case_id']:x for x in j(F/'benchmark_questions.json')}
for p in (R/'final').glob('*.jsonl'):
 rs=l(p); scored=[r for r in rs if r['strict'] is not None]
 calls=[r for r in rs if r['model_calls']]
 data[p.name]=dict(n=len(rs),model_calls=sum(r['model_calls'] for r in rs),pdf=Counter(cases[r['case_id']]['source_pdf'] for r in scored),category=Counter(r['category'] for r in scored),excluded=Counter(r['category'] for r in rs if r['strict'] is None),correct=sum(r['strict'] for r in scored),refused=sum(bool(r.get('abstention')) for r in scored),latency_ms=np.percentile([r['latency_ms'] for r in calls or rs],[50,95]).tolist(),errors=sum(bool(r['error']) for r in rs),unverified=sum(r['answer'].startswith('Chưa xác minh') for r in calls))
data['multiturn']=sum(r['case_pass'] for r in j(F/'multiturn_readjudication.json'))
data['external']=[(x['company'],x['on'],x['ok']) for x in j(R/'external.json')]
data['tests']={}
for f in [R/'final/tests.xml',R/'final/browser.xml',*work.glob('*.xml')]:
 t=ET.parse(f).find('testsuite')
 data['tests'][f.as_posix()]={k:t.attrib[k] for k in ['timestamp','tests','errors','failures','skipped']}
save(work/'checks.json',data)
print({k:v for k,v in data.items() if k not in ['Final','tests']},data['Final']['pdf_sha256_ok'],data['Final']['gold_match'])

