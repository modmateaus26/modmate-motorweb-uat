from html.parser import HTMLParser
from pathlib import Path
import json
class P(HTMLParser):
 def __init__(self):
  super().__init__();self.stack=[];self.nodes=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs); n={'tag':tag,'attrs':a,'text':'','parents':list(self.stack)}; self.nodes.append(n)
  if tag not in {'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}:self.stack.append(n)
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i]['tag']==tag:self.stack=self.stack[:i];break
 def handle_data(self,data):
  for n in self.stack:n['text']+=data
root=Path(__file__).resolve().parents[1]/'frontend'
files=sorted(str(p.relative_to(root).with_suffix('')) for p in root.rglob('*.html'))
out={}
for f in files:
 p=P();p.feed((root/f'{f}.html').read_text());n=p.nodes
 if not any(t['attrs'].get('id')=='site-nav' for t in n): continue
 def inid(t,id):return any(x['attrs'].get('id')==id for x in t['parents'])
 def opts(id):return [x for x in n if x['tag']=='option' and inid(x,id)]
 def attr(x,k,d=''):return x['attrs'].get(k,d)
 def val(x):return attr(x,'value',x['text'].strip())
 def cls(x,c):return c in attr(x,'class').split()
 def default(t):
  if t['tag']=='select':
   o=opts(attr(t,'id'));return val(next((x for x in o if 'selected' in x['attrs']),o[0])) if o else ''
  return attr(t,'value')
 out[f]={'bodyClass': next((attr(t,'class') for t in n if t['tag']=='body'),''),'ids':{attr(t,'id'):{'value':default(t),'attrs':t['attrs'],'text':t['text'].strip()} for t in n if 'id' in t['attrs']},
  'nav':[{'href':attr(a,'href'),'text':a['text'].strip()} for a in n if a['tag']=='a' and inid(a,'site-nav')],
  'plans':[{'plan':attr(b,'data-plan'),'text':b['text'].strip()} for b in n if cls(b,'choose-plan')],
  'planoptions':[val(o) for o in opts('listingPlan')],
  'contactoptions':[(val(o),o['text'].strip()) for o in opts('contactType')],
  'report_ctas':[(attr(a,'href'),a['text'].strip()) for a in n if a['tag']=='a' and '/builds' in attr(a,'href')],
  'inline':[x['text'] for x in n if x['tag']=='script' and 'src' not in x['attrs'] and any(y['tag']=='head' for y in x['parents'])],
  'hooks':sum('data-report-hook' in t['attrs'] for t in n),
  'supplier_href':next((attr(a,'href') for a in n if a['tag']=='a' and 'Contact our business team' in a['text']),None)}
print(json.dumps(out))
