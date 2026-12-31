import json,hashlib,sys
from pathlib import Path
from html.parser import HTMLParser
from dictionary_renderer import render
raw=Path('higher-order-result.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='50886b197f7cd65096befb3c75e95591cee6a413bc30084845a3b08857cc17fe'
prior={x['id']:x for x in json.loads(raw)['cases']}
class Table(HTMLParser):
 def __init__(self,s):
  super().__init__(convert_charrefs=True);self.rows=[];self.scopes=[];self.row=None;self.cell=None;self.feed(s);self.close()
 def handle_starttag(self,t,a):
  if t=='tr':self.row=[]
  if t in ('td','th'):self.cell='';self.scopes.append((t,dict(a).get('scope')))
 def handle_data(self,d):
  if self.cell is not None:self.cell+=d
 def handle_endtag(self,t):
  if t in ('td','th'):self.row.append(self.cell);self.cell=None
  if t=='tr':self.rows.append(self.row);self.row=None
h=['Field name','Declared type','Description','Unit','Contract required','Observed required','Observed non-null','Absent','Null','Observed']
fields=[dict(name='c',type='string',description='Café & tea',required=False),dict(name='a',type='integer',description='a < b',required=True,unit='pieces'),dict(name='b',type='boolean',description='東京',required=True)]
cases=[]
for mode in ['MISSING','NULL']:
 counts=prior[mode+'-parity-0']['actual']['columns'];r=render(fields,list(reversed(counts)))
 need='Yes' if mode=='NULL' else 'No';absent='0 / 4' if mode=='NULL' else '2 / 4';null='2 / 4' if mode=='NULL' else '0 / 4'
 expected=[h,['c','string','Café & tea','Not specified','No',need,'No',absent,null,'2 / 4'],['a','integer','a < b','pieces','Yes',need,'No',absent,null,'2 / 4'],['b','boolean','東京','Not specified','Yes',need,'No',absent,null,'2 / 4']]
 tree=Table(r['html']);plain=[line.split('\t') for line in r['text'].splitlines()[3:]]
 actual=dict(html=tree.rows,text=plain,scopes_ok=tree.scopes[:10]==[('th','col')]*10 and tree.scopes[10::10]==[('th','row')]*3,hashes_ok=all(hashlib.sha256(r[k].encode()).hexdigest()==r[k+'_sha256'] for k in ('html','text')))
 want=dict(html=expected,text=expected,scopes_ok=True,hashes_ok=True)
 cases.append(dict(id=mode+'-fields-order-and-text-parity',args=dict(fields=fields,column_counts=list(reversed(counts))),expected=want,actual=actual,pass_=actual==want,html_sha256=r['html_sha256'],text_sha256=r['text_sha256']))
 # Contract declaration and observed requiredness are not the same.
 assert expected[1][4]=='No' and (mode!='NULL' or expected[1][5]=='Yes')
# Invalid mixed denominators are not a valid single snapshot.
counts=[dict(c) for c in prior['NULL-parity-0']['actual']['columns']];counts[0].update(denominator=5,observed=3)
try:render(fields,counts);actual='accepted'
except ValueError:actual='refused'
cases.append(dict(id='mixed-snapshot-denominators',args=dict(fields=fields,column_counts=counts),expected='refused',actual=actual,pass_=actual=='refused'))
print(json.dumps(dict(target_commit='764db1a9b32eb9efe36ad8c4ebf3c3efbe6d9d9a',target_sha256=hashlib.sha256(Path('dictionary_renderer.py').read_bytes()).hexdigest(),python=sys.version,scope='exact structured HTML and tabular text cells from supplied synthetic counts; no browser rendering or accessibility certification, no schema correctness claim',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
