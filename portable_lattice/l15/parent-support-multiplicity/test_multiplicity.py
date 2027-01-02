import base64,copy,hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,timeout=180)
def invoke(path,q):
 r=call(path,q);assert r.returncode==0,r.stderr;return r.stdout
def chunk(b,o):return dict(offset=o,length=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def resume(raw):
 n=len(raw)//2;a,b=raw[:n],raw[n:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=json.loads(invoke(ROOT/'portable_lattice/l16/stream-resume/stream_resume.py',dict(operation='checkpoint',prefix=pre)))
 return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,n)] if b else [])
def enc(v,end=b'\n'):return canon(dict(doc=canon(v).decode()))+end
def criterion(k,mode='present',kind='integer',path=None,nullable=False,required=True,card=None):
 return dict(parent_path=path if path is not None else [dict(key='rows'),dict(any_index=True)],child_contracts=[dict(key=k,allowed_kind=kind,required=required,nullable=nullable,cardinality=card)],witness_subset=dict(keys=[k],mode=mode))
C=ROOT/'portable_lattice/l15/source-bound-joint/source_bound.py'
def pin(q):
 q["c_stdout_sha256"]=sha(invoke(C,q["c_request"]));return q
def bind(before,after,crit=None,thresholds=None):
 common=dict(before_resume=resume(before),after_resume=resume(after),document_field="doc")
 return pin(dict(c_request={**common,**(crit or criterion("a"))},thresholds=thresholds if thresholds is not None else [{"min_count":2,"min_fraction":None},{"min_count":None,"min_fraction":{"numerator":1,"denominator":1}}]))
def walk(d,path):
 if not path:return [d] if type(d) is dict else []
 node,*rest=path
 if 'key' in node:return walk(d[node['key']],rest) if type(d) is dict and node['key'] in d else []
 if type(d) is not list:return []
 if 'index' in node:return walk(d[node['index']],rest) if 0<=node['index']<len(d) else []
 return [p for v in d for p in walk(v,rest)]
def predicate(p,c):
 m=c['witness_subset']['mode'];contracts={x['key']:x for x in c['child_contracts']}
 for k in c['witness_subset']['keys']:
  v=contracts[k]
  if m=='present':ok=k in p
  elif m=='nonnull':ok=k in p and p[k] is not None
  elif k not in p:ok=not v['required']
  elif p[k] is None:ok=v['nullable']
  else:
   ok=type(p[k]).__name__==dict(string='str',integer='int',real='float',boolean='bool',object='dict',array='list')[v['allowed_kind']]
   if ok and v['cardinality'] is not None:ok=v['cardinality']['min']<=len(p[k])<=v['cardinality']['max']
  if not ok:return False
 return True
from collections import Counter
from fractions import Fraction
def example():return json.loads((P/'example.json').read_bytes())
class Tests(unittest.TestCase):
 def good(self,q,docs):
  p=call(P/'multiplicity.py',q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  for side,ds in zip(('before','after'),docs):
   h=Counter();t=Counter();individual=[0]*len(q['thresholds']);no=0
   for d in ds:
    ps=walk(d,q['c_request']['parent_path']);n=len(ps);k=sum(predicate(x,q['c_request']) for x in ps)
    h[n,k]+=1
    if n==0:no+=1;continue
    flags=[]
    for j,f in enumerate(q['thresholds']):
     v=(f['min_count'] is None or k>=f['min_count']) and (f['min_fraction'] is None or Fraction(k,n)>=Fraction(f['min_fraction']['numerator'],f['min_fraction']['denominator']))
     flags.append(v);individual[j]+=v
    t[tuple(flags)]+=1
   x=r['sides'][side]
   self.assertEqual(x['histogram'],[dict(eligible_parents=n,qualifying_parents=k,document_count=v) for (n,k),v in sorted(h.items())])
   self.assertEqual(x['eligible_documents'],len(ds)-no);self.assertEqual(x['no_eligible_documents'],no)
   self.assertEqual(x['none_qualifying_documents'],sum(v for (n,k),v in h.items() if n and k==0))
   self.assertEqual(x['all_qualifying_documents'],sum(v for (n,k),v in h.items() if n and n==k))
   self.assertEqual(x['any_qualifying_documents'],sum(v for (n,k),v in h.items() if k))
   self.assertEqual(x['threshold_patterns'],[dict(passes=list(flags),document_count=v) for flags,v in sorted(t.items())])
   self.assertEqual([a['satisfying_document_count'] for a in x['thresholds']],individual)
  return r
 def refuse(self,q):
  r=call(P/'multiplicity.py',q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_equal_marginal_different_distribution(self):
  b=[dict(rows=[dict(a=1),{},{}]),dict(rows=[dict(a=1)]*3)];a=[dict(rows=[dict(a=1),dict(a=1),{}])]*2
  r=self.good(example(),(b,a));self.assertEqual(r['sides']['before']['thresholds'][0]['satisfying_document_count'],1);self.assertEqual(r['sides']['after']['thresholds'][0]['satisfying_document_count'],2)
  self.assertEqual(r['sides']['before']['all_qualifying_documents'],1);self.assertEqual(r['sides']['after']['all_qualifying_documents'],0)
 def test_no_vacuous_all(self):
  d=[{},dict(rows=[None,False]),dict(rows=[{}])]
  q=bind(b''.join(enc(x) for x in d),b'\xff\n',thresholds=[dict(min_count=None,min_fraction=dict(numerator=0,denominator=1))])
  r=self.good(q,(d,[]));self.assertEqual(r['sides']['before']['thresholds'][0]['satisfying_document_count'],1);self.assertEqual(r['sides']['before']['all_qualifying_documents'],0)
  self.assertIsNone(r['sides']['after']['thresholds'][0]['rate'])
 def test_fraction_boundary_conjunction(self):
  d=[dict(rows=[dict(a=1),{},{}]),dict(rows=[dict(a=1),{}]),dict(rows=[dict(a=1),dict(a=1),{}])]
  q=bind(b''.join(enc(x) for x in d),b'',thresholds=[dict(min_count=2,min_fraction=dict(numerator=1,denominator=2)),dict(min_count=None,min_fraction=dict(numerator=2,denominator=3))])
  self.good(q,(d,[]))
 def test_types(self):
  d=[dict(rows=[dict(a=False),dict(a=1),dict(a=1.0),dict(a=None),{}])]
  self.good(bind(enc(d[0]),b'',criterion('a','conform','integer')),(d,[]))
 def test_repeated_equal_occurrences(self):
  d=[dict(rows=[dict(a=1)]*100)]
  self.good(bind(enc(d[0]),b'',thresholds=[dict(min_count=100,min_fraction=dict(numerator=1,denominator=1))]),(d,[]))
 def test_witness_cap_no_echo(self):
  d=[dict(rows=[dict(a=1,secret='SYNTH_PRIVATE_'+str(i))]) for i in range(12)]
  q=bind(b''.join(enc(x,b'\r\n') for x in d),b'');self.good(q,(d,[]))
  o=call(P/'multiplicity.py',q);self.assertNotIn(b'SYNTH_PRIVATE',o.stdout);self.assertNotIn(b'physical_line_sha256',o.stdout)
 def test_stale_receipt(self):
  q=example();q['c_stdout_sha256']='0'*64;self.refuse(q)
 def test_threshold_refusals(self):
  for t in ([],[dict(min_count=None,min_fraction=None)],[dict(min_count=True,min_fraction=None)],[dict(min_count=0,min_fraction=None)],[dict(min_count=1,min_fraction=dict(numerator=2,denominator=1))],[dict(min_count=1,min_fraction=dict(numerator=0,denominator=0))],[dict(min_count=1,min_fraction=None)]*9):
   q=example();q['thresholds']=t;self.refuse(q)
 def test_8_thresholds(self):
  d=[dict(rows=[dict(a=1)]*4+[{}]*4)]
  self.good(bind(enc(d[0]),b'',thresholds=[dict(min_count=i,min_fraction=None) for i in range(1,9)]),(d,[]))
 def test_invalid_source(self):
  q=example();q['c_request']['before_resume']['checkpoint']['pending_bytes']+=1;self.refuse(q)
 def test_seeded(self):
  rng=random.Random(161)
  for _ in range(5):
   ds=[dict(rows=[{k:rng.choice([None,1,True,1.0]) for k in ('a','b') if rng.randrange(2)} for i in range(rng.randrange(5))]) for j in range(3)]
   self.good(bind(b''.join(enc(x) for x in ds),b'',criterion('a',rng.choice(['present','nonnull','conform']))),(ds,[]))
if __name__=='__main__':unittest.main(verbosity=2)
