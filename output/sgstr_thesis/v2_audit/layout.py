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
import pymupdf as fitz,zipfile,re
from docx import Document
from lxml import etree as ET
from collections import Counter
def structure(f):
 d=Document(f)
 with zipfile.ZipFile(f) as z:
  assert z.testzip() is None
  for n in z.namelist():
   if n.endswith(('.xml','.rels')):ET.fromstring(z.read(n))
  x=ET.fromstring(z.read('word/document.xml'))
  bookmarks=x.xpath('//w:bookmarkStart/@w:name',namespaces=x.nsmap)
  refs=re.findall(r'\b(?:PAGEREF|REF)\s+([^\s\\]+)',' '.join(x.xpath('//w:instrText/text()',namespaces=x.nsmap)))
  anchors=x.xpath('//w:hyperlink/@w:anchor',namespaces=x.nsmap)
  parts=[k for k in z.namelist() if k.startswith(('word/header','word/footer','word/footnotes','word/endnotes'))]
  math=[''.join(n.itertext()) for n in x.xpath('//m:oMath',namespaces=x.nsmap)]
  images=[hashlib.sha256(z.read(k)).hexdigest() for k in z.namelist() if k.startswith('word/media/')]
 texts=[p.text for p in d.paragraphs]
 text='\n'.join(texts[220:])
 labels=set(re.findall(r'(?m)^((?:Bảng|Hình) [A-C1-6]\.\d+)\.',text))
 refs2=set(re.findall(r'(?:Bảng|Hình) [A-C1-6]\.\d+',text))
 sect=set(re.findall(r'(?m)^([A-C1-6](?:\.\d+){1,3})\. ',text))
 links=set(re.findall(r'(?:[Mm]ục|[Pp]hần|[Pp]hụ lục) ([A-C1-6](?:\.\d+){1,3})',text))
 return dict(tables=len(d.tables),pictures=len(d.inline_shapes),sections=len(d.sections),parts=parts,bookmarks=len(bookmarks),fields=len(refs),bad=list((set(refs)|set(anchors))-set(bookmarks)),math=math,images=images,badlabels=list(refs2-labels),badsections=list(links-sect),flags=re.findall(r'Error!|TODO|FIXME|Placeholder|Bookmark not defined|Reference source not found',text,re.I))
v1,v2=[structure(next(D.glob('*HOP_v'+i+'.docx'))) for i in '12']
print('images missing',len(set(v1['images'])-set(v2['images'])),'math',len(v1['math']),len(v2['math']),v1['math']==v2['math'])
for v in [v1,v2]:print({k:a for k,a in v.items() if k not in ('images','math')})
pdf=fitz.open(next(D.glob('*HOP_v2.pdf')))
xs=[]
for n,page in enumerate(pdf):
 t=' '.join(page.get_text().split())
 xs.append([n+1,t[:46],t[-45:],len(t)])
 if 'Error!' in t or len(t)<55 or 'Bảng 4.5.' in t or '5.4.8.' in t or 'A.9.1.' in t:print(xs[-1])
print('pages',len(pdf))
save(work/'layout.json',dict(before=v1,after=v2,pages=xs))
sheet=fitz.open()
for n,page in enumerate(pdf):
 if n%30==0:thumb=sheet.new_page(width=6*166,height=5*242)
 a,b=n%6*166,n%30//6*242
 thumb.show_pdf_page(fitz.Rect(a,b,a+165,b+230),pdf,n)
 thumb.insert_text((a+68,b+238),str(n+1),fontsize=9)
 if n%30==29 or n==len(pdf)-1:thumb.get_pixmap().save(work/f'pages{n//30}.png')

