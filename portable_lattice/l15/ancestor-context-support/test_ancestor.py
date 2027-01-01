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
def bind(before,after,crit=None,depth=2):
 common=dict(before_resume=resume(before),after_resume=resume(after),document_field="doc")
 crit=crit or criterion("a",path=[dict(key="groups"),dict(any_index=True),dict(key="rows"),dict(any_index=True)])
 return pin(dict(c_request={**common,**crit},ancestor_prefix_length=depth))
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
def rawwalk(d,path):
 if not path:return [d]
 q,*rest=path
 if 'key' in q:return rawwalk(d[q['key']],rest) if type(d) is dict and q['key'] in d else []
 if type(d) is not list:return []
 if 'index' in q:return rawwalk(d[q['index']],rest) if 0<=q['index']<len(d) else []
 return [o for x in d for o in rawwalk(x,rest)]
class Tests(unittest.TestCase):
 def good(self,q,docs):
  p=call(P/'ancestor.py',q);self.assertEqual((p.returncode,p.stderr),(0,b''));r=json.loads(p.stdout)
  path=q['c_request']['parent_path'];cut=q['ancestor_prefix_length']
  for side,ds in zip(('before','after'),docs):
   hist=Counter();scalar=0;missing=0;doc_any=doc_every=doc_container=doc_eligible=doc_every_eligible=0;zero=0
   for d in ds:
    prefix=rawwalk(d,path[:cut]);missing+=not prefix
    scalar+=sum(type(a) not in (dict,list) for a in prefix)
    local=[]
    for a in prefix:
     if type(a) not in (dict,list):continue
     ps=walk(a,path[cut:]);n=len(ps);k=sum(predicate(x,q['c_request']) for x in ps)
     hist[n,k]+=1;local.append((n,k))
    doc_container+=bool(local);doc_eligible+=any(n for n,k in local);doc_any+=any(k for n,k in local)
    doc_every+=bool(local) and all(k for n,k in local)
    eligible=[k for n,k in local if n]
    doc_every_eligible+=bool(eligible) and all(eligible)
   x=r['sides'][side]
   self.assertEqual(x['ancestor_histogram'],[dict(eligible_parents=n,qualifying_parents=k,ancestor_count=v) for (n,k),v in sorted(hist.items())])
   self.assertEqual(x['noncontainer_prefix_occurrences'],scalar);self.assertEqual(x['documents_without_prefix'],missing)
   self.assertEqual(x['documents_with_ancestor_container'],doc_container);self.assertEqual(x['documents_with_eligible_descendant'],doc_eligible)
   self.assertEqual(x['documents_with_any_qualifying_descendant'],doc_any);self.assertEqual(x['documents_with_every_container_qualifying'],doc_every)
   self.assertEqual(x['documents_with_every_eligible_container_qualifying'],doc_every_eligible)
   self.assertEqual(x['ancestor_containers_without_eligible_parent'],sum(v for (n,k),v in hist.items() if not n))
  return r
 def refuse(self,q):
  p=call(P/'ancestor.py',q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_equal_document_totals_different_ancestor_partition(self):
  b=[dict(groups=[dict(rows=[dict(a=1),dict(a=1)]),dict(rows=[{},{}])])]
  a=[dict(groups=[dict(rows=[dict(a=1),{}]),dict(rows=[dict(a=1),{}])])]
  r=self.good(example(),(b,a));self.assertEqual(r['sides']['before']['ancestor_any_qualifying'],1);self.assertEqual(r['sides']['after']['ancestor_any_qualifying'],2)
  self.assertEqual(r['sides']['before']['ancestor_all_qualifying'],1);self.assertEqual(r['sides']['after']['ancestor_all_qualifying'],0)
 def test_mixed_missing_scalar_empty(self):
  d=[{},dict(groups=[None,1,[],{},dict(rows=[]),dict(rows=[dict(a=1)])]),dict(groups=[])]
  o=self.good(bind(b''.join(enc(x) for x in d),b'\xff\n'),(d,[]));self.assertEqual(o['sides']['before']['noncontainer_prefix_occurrences'],2)
  self.assertEqual(o['sides']['before']['documents_with_every_container_qualifying'],0)
  self.assertEqual(o['sides']['before']['documents_with_every_eligible_container_qualifying'],1)
 def test_array_ancestor(self):
  d=[dict(groups=[[dict(a=1),{}],[],[dict(a=1)]])]
  c=criterion('a',path=[dict(key='groups'),dict(any_index=True),dict(any_index=True)])
  self.good(bind(enc(d[0]),b'',c,2),(d,[]))
 def test_literal_key_index(self):
  d=[{'0':[{'0':{'rows':[dict(a=1)]}}]}]
  c=criterion('a',path=[dict(key='0'),dict(index=0),dict(key='0'),dict(key='rows'),dict(any_index=True)])
  self.good(bind(enc(d[0]),b'',c,3),(d,[]))
 def test_mode_and_repeated_occurrences(self):
  d=[dict(groups=[dict(rows=[dict(a=1),dict(a=1),dict(a=True),dict(a=1.0),dict(a=None)])])]
  c=criterion('a','conform','integer',path=[dict(key='groups'),dict(any_index=True),dict(key='rows'),dict(any_index=True)])
  self.good(bind(enc(d[0]),b'',c),(d,[]))
 def test_zero_no_denominator(self):
  d=[{},dict(groups=[None,{}])]
  r=self.good(bind(b''.join(enc(x) for x in d),b''),(d,[]))
  self.assertIsNone(r['sides']['after']['ancestor_any_rate']);self.assertIsNone(r['sides']['before']['eligible_ancestor_any_rate'])
 def test_stale_receipt_or_checkpoint(self):
  q=example();q['c_stdout_sha256']='0'*64;self.refuse(q)
  q=example();q['c_request']['before_resume']['checkpoint']['pending_bytes']+=1;self.refuse(q)
 def test_invalid_prefix(self):
  for cut in (0,4,-1,True,5):
   q=example();q['ancestor_prefix_length']=cut;self.refuse(q)
 def test_witness_cap_and_no_echo(self):
  d=[dict(groups=[dict(rows=[dict(a=1,secret='SYNTH_SECRET_'+str(i))])]) for i in range(12)]
  q=bind(b''.join(enc(x) for x in d),b'');self.good(q,(d,[]));p=call(P/'ancestor.py',q)
  self.assertNotIn(b'SYNTH_SECRET',p.stdout);self.assertNotIn(b'physical_line_sha256',p.stdout)
 def test_exact_1000_prefix_occurrences(self):
  d=[dict(groups=[{}]*1000)]
  r=self.good(bind(enc(d[0]),b''),(d,[]));self.assertEqual(r['sides']['before']['ancestor_container_count'],1000)
  self.assertEqual(r['sides']['before']['ancestor_containers_without_eligible_parent'],1000)
 def test_multi_child_subset(self):
  d=[dict(groups=[dict(rows=[dict(a=1,b=2),dict(a=1)]),dict(rows=[dict(a=1,b=None),dict(a=1,b=2)])])]
  c=criterion('a','nonnull',path=[dict(key='groups'),dict(any_index=True),dict(key='rows'),dict(any_index=True)])
  c['child_contracts'].append(criterion('b')['child_contracts'][0]);c['witness_subset']['keys'].append('b')
  self.good(bind(enc(d[0]),b'',c),(d,[]))
 def test_raw_transport(self):
  for raw in (b'{"c_request":{},"c_request":{}}',b'{"ancestor_prefix_length":NaN}',bytes([255])):
   p=subprocess.run([sys.executable,'-I','-B',str(P/'ancestor.py')],input=raw,capture_output=True)
   self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded(self):
  rng=random.Random(177)
  for _ in range(5):
   ds=[dict(groups=[dict(rows=[{'a':rng.choice([1,True,None])} if rng.randrange(2) else {} for _ in range(rng.randrange(4))]) for _ in range(rng.randrange(4))]) for j in range(3)]
   self.good(bind(b''.join(enc(x) for x in ds),b''),(ds,[]))
if __name__=='__main__':unittest.main(verbosity=2)
