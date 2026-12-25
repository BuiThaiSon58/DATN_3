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
import subprocess
def digest():
 paths=subprocess.check_output(['git','ls-files','-z','src','experiments','configs','data/gold','data/queries','data/chunks','apps/chatbot','tests','chunk/benchmark','results/chatbot/revision','results/chatbot/final_acceptance','results/rq1_rq2/final-official-20261224','results/rq2/frozen-gold-20261224']).decode().split('\0')
 files=[Path(p) for p in paths if p and Path(p).is_file() and not Path(p).name.startswith('.env')]+list(D.glob('*HOP_v1.*'))+list(C.glob('pdf/*.pdf'))+list(Path('data/pdf').glob('*.pdf'))
 return {p.as_posix():sha(p) for p in files}
dst=work/'protected.json'
h=digest()
if not dst.exists():save(dst,h)
else:assert h==j(dst),[k for k,v in h.items() if j(dst).get(k)!=v]
print(len(h))
