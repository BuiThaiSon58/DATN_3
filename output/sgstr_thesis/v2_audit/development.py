"""Development-only component checks. No external models or changes to official outputs."""
from pathlib import Path
import sys,asyncio,json
root=Path.cwd()
sys.path.insert(0,str(root/'tests/chatbot'))
import run_acceptance as demo
import run_questions as rq
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=False)
demo.OUT=out
async def test():
 for on in (False,True):
  await demo.run("demo",on,demo.cases)
asyncio.run(test())
opts=rq.RetrievalOptions(document_ids=["doc_"+"a"*64], ranking="soft", sgstr=True, top_k=None)
rq.benchmark(rq.read(rq.CORPUS),out,opts)
for f in out.glob('*.jsonl'):
 data=rq.read(f)
 if f.name.startswith('demo'):
  print(f.name,len(data),sum(x['strict'] is True for x in data),sum(x['model_calls'] for x in data),sum(bool(x['error']) for x in data))
 else:print(len(data),sum(sum(x['units'].values()) for x in data))
