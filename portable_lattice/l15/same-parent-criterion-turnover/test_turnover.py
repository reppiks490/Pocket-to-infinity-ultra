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
 for side in ('old','new'):q[side+'_stdout_sha256']=sha(invoke(C,q[side+'_request']))
 return q
def bind(before,after,old=None,new=None):
 common=dict(before_resume=resume(before),after_resume=resume(after),document_field='doc')
 return pin(dict(old_request={**common,**(old or criterion('a'))},new_request={**common,**(new or criterion('b'))}))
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
def example():return json.loads((P/'example.json').read_bytes())
class Tests(unittest.TestCase):
 def run_ok(self,q,docs):
  r=call(P/'turnover.py',q);self.assertEqual((r.returncode,r.stderr),(0,b''));o=json.loads(r.stdout)
  for side,ds in zip(('before','after'),docs):
   parents=[];document=[];distinct=0
   for d in ds:
    checks=[tuple(predicate(p,q[k+'_request']) for k in ('old','new')) for p in walk(d,q['old_request']['parent_path'])]
    parents.extend(checks)
    if checks:
     a=any(x for x,y in checks);b=any(y for x,y in checks);document.append((a,b));distinct+=a and b and not any(x and y for x,y in checks)
   def tally(xs):return dict(denominator=len(xs),both=xs.count((True,True)),old_only=xs.count((True,False)),new_only=xs.count((False,True)),neither=xs.count((False,False)),both_rate=None if not xs else dict(numerator=xs.count((True,True)),denominator=len(xs)))
   self.assertEqual(o['sides'][side]['parents'],tally(parents));self.assertEqual(o['sides'][side]['eligible_documents'],tally(document));self.assertEqual(o['sides'][side]['both_document_but_no_joint_parent'],distinct)
  return o
 def refuse(self,q):
  r=call(P/'turnover.py',q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_same_marginals_different_parent_intersection(self):
  q=example();b=[dict(rows=[dict(a=1),dict(b=2)])];a=[dict(rows=[dict(a=1,b=2),{}])]
  r=self.run_ok(q,(b,a));self.assertEqual(r['sides']['before']['parents']['both'],0);self.assertEqual(r['sides']['after']['parents']['both'],1)
 def test_identical_criteria(self):
  q=example();q['new_request']=copy.deepcopy(q['old_request']);q['new_stdout_sha256']=q['old_stdout_sha256']
  self.run_ok(q,([dict(rows=[dict(a=1),dict(b=2)])],[dict(rows=[dict(a=1,b=2),{}])]))
 def test_zero_eligible(self):
  d=[dict(rows=[None,1]),{}];self.run_ok(bind(b''.join(enc(x) for x in d),b'\xff\n'),(d,[]))
 def test_receipt_and_source(self):
  for side in ('old','new'):
   q=example();q[side+'_stdout_sha256']='0'*64;self.refuse(q)
  q=example();q['new_request']['before_resume']=q['new_request']['after_resume'];self.refuse(pin(q))
 def test_different_typed_path(self):
  q=example();q['new_request']['parent_path']=[dict(key='rows'),dict(index=0)];self.refuse(pin(q))
 def test_witness_cap(self):
  d=[dict(rows=[dict(a=i,b=i,hidden='SYNTH_SECRET_'+str(i))]) for i in range(12)]
  q=bind(b''.join(enc(x,b'\r\n') for x in d),b'');self.run_ok(q,(d,[]));r=call(P/'turnover.py',q)
  self.assertNotIn(b'SYNTH_SECRET',r.stdout);self.assertNotIn(b'physical_line_sha256',r.stdout)
 def test_modes_and_types(self):
  d=[dict(rows=[dict(a=False),dict(a=1),dict(a=1.0),dict(a=None),{}])]
  self.run_ok(bind(enc(d[0]),b'',criterion('a','conform','integer'),criterion('a','nonnull')), (d,[]))
 def test_optional_cardinality(self):
  d=[dict(rows=[dict(a=[]),dict(a=[1,2]),dict(a=None),{}])]
  self.run_ok(bind(enc(d[0]),b'',criterion('a','conform','array',nullable=True,required=False,card=dict(min=1,max=2)),criterion('a','present')), (d,[]))
 def test_key_index(self):
  d=[{'0':{'a':1,'b':2},'rows':[{'a':1}]}];p=[dict(key='0')]
  self.run_ok(bind(enc(d[0]),b'',criterion('a',path=p),criterion('b',path=p)),(d,[]))
 def test_multi_child_subsets(self):
  d=[dict(rows=[dict(a=1,b=2),dict(a=1,c=3),dict(b=2,c=3),dict(a=1,b=2,c=3),{}])]
  old=criterion('a','conform');old['child_contracts'].append(criterion('b')['child_contracts'][0]);old['witness_subset']['keys'].append('b')
  new=criterion('b','nonnull');new['child_contracts'].append(criterion('c')['child_contracts'][0]);new['witness_subset']['keys'].append('c')
  r=self.run_ok(bind(enc(d[0]),b'',old,new),(d,[]));self.assertEqual(r['sides']['before']['parents']['both'],1)
 def test_raw_refusal(self):
  for raw in (b'{"old_request":{},"old_request":{}}',b'{"old_request":NaN}',b'{"old_request":1.0}'):
   r=subprocess.run([sys.executable,'-I','-B',str(P/'turnover.py')],input=raw,capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_seeded(self):
  rng=random.Random(150)
  for _ in range(5):
   d=[dict(rows=[{k:rng.choice([None,1,True,1.0]) for k in ('a','b') if rng.randrange(2)} for i in range(rng.randrange(4))]) for j in range(3)]
   q=bind(b''.join(enc(x) for x in d),b'',criterion('a',rng.choice(['present','nonnull','conform'])),criterion('b',rng.choice(['present','nonnull','conform'])))
   self.run_ok(q,(d,[]))
if __name__=='__main__':unittest.main(verbosity=2)
