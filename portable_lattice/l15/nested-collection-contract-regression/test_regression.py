import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'collection_regression.py'
E=ROOT/'portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py';C=ROOT/'portable_lattice/l15/source-bound-joint/source_bound.py';A=ROOT/'portable_lattice/l15/parent-context/parent_context.py';RES=ROOT/'portable_lattice/l16/stream-resume/stream_resume.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=180)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return sha(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def chunk(data,offset):return dict(offset=offset,length=len(data),sha256=sha(data),base64=base64.b64encode(data).decode())
def resume(raw):
 mid=len(raw)//2;a,b=raw[:mid],raw[mid:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=actual(RES,dict(operation='checkpoint',prefix=pre))
 return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,mid)] if b else [])
def enc(docs):
 return b'\r\n'.join(canon(dict(doc=json.dumps(x,ensure_ascii=False,separators=(',',':')))) for x in docs)
def er(b,a,braw=None,araw=None,path=None,rr=None,oc=None):
 path=[{'key':'secret-items'}] if path is None else path;rr=rr or dict(min=1,max=1);oc=oc or dict(min=1,max=1)
 c=dict(before_resume=resume(enc(b) if braw is None else braw),after_resume=resume(enc(a) if araw is None else araw),document_field='doc',parent_path=path+[{'any_index':True}],child_contracts=[dict(key='a',allowed_kind='integer',required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=['a'],mode='present'))
 ar=dict(before=b,after=a,parent_path=path,parent_kind='array',child_contracts=[],parent_cardinality=rr,co_occurrence=None)
 return dict(nested_request=c,nested_stdout_sha256=digest(C,c),collection_path=path,raw_cardinality=rr,object_cardinality=oc,array_context_stdout_sha256=digest(A,ar))
def side(q,label):return dict(request=q,stdout_sha256=digest(E,q),selected_side=label)
def policy(rejected='accepted_only',coverage=fr(1,1),minimum=1):
 return dict(rejected_policy=rejected,min_accepted_documents=1,min_reached_arrays=minimum,min_array_documents=1,min_reached_document_fraction=coverage,min_both_within_array_fraction=fr(1,1),min_every_array_within_document_fraction=fr(1,1))
def pair(b,a,p=None,rr=None,oc=None,braw=None,araw=None,path=None):
 # Independently supplied original audits, caller explicit selected side.
 x=er(b,b,braw,braw,path,rr,oc);y=er(a,a,araw,araw,path,rr,oc)
 return dict(before=side(x,'before'),after=side(y,'after'),contract=p or policy())
def sample():
 b=[{'secret-items':[{'a':1}]},{'secret-items':[{'a':2}]}];a=[{'secret-items':[{'a':1}]},{}];return pair(b,a)
def reached(v,path):
 if not path:return [v]
 s=path[0]
 if 'key' in s:return reached(v[s['key']],path[1:]) if type(v) is dict and s['key'] in v else []
 if type(v) is not list:return []
 if 'index' in s:return reached(v[s['index']],path[1:]) if 0<=s['index']<len(v) else []
 return [t for x in v for t in reached(x,path[1:])]
def oracle(docs,path,rr,oc):
 arrays=0;both=0;docs_with=0;every=0;empty=0
 for d in docs:
  ar=[a for a in reached(d,path) if type(a) is list];arrays+=len(ar);docs_with+=bool(ar);empty+=sum(not a for a in ar)
  k=sum(rr['min']<=len(a)<=rr['max'] and oc['min']<=sum(type(x) is dict for x in a)<=oc['max'] for a in ar);both+=k;every+=bool(ar) and k==len(ar)
 return [(docs_with,len(docs)),(both,arrays),(every,docs_with)],empty
class Tests(unittest.TestCase):
 def check(self,q,b,a):
  r=actual(ENTRY,q);self.assertEqual(r['request_sha256'],sha(canon(q)));self.assertEqual(r['before_stdout_sha256'],q['before']['stdout_sha256']);self.assertEqual(r['after_stdout_sha256'],q['after']['stdout_sha256'])
  z=q['before']['request'];x,ex=oracle(b,z['collection_path'],z['raw_cardinality'],z['object_cardinality']);y,ey=oracle(a,z['collection_path'],z['raw_cardinality'],z['object_cardinality'])
  self.assertEqual(r['count_deltas']['empty_arrays'],ey-ex)
  for c,(ln,ld),(rn,rd) in zip(r['clauses'],x,y):
   self.assertEqual((c['before_numerator'],c['before_denominator'],c['after_numerator'],c['after_denominator']),(ln,ld,rn,rd))
   self.assertEqual(frac(c['rate_delta']) if c['rate_delta'] else None,Fraction(rn,rd)-Fraction(ln,ld) if ld and rd else None)
  return r
 def test_coverage_regression(self):
  b=[{'secret-items':[{'a':1}]},{'secret-items':[{'a':2}]}];a=[{'secret-items':[{'a':1}]},{}];r=self.check(sample(),b,a)
  self.assertEqual(r['clauses'][0]['transition'],'definite_regression');self.assertEqual(r['clauses'][1]['transition'],'stable_met');self.assertNotIn(b'secret-items',canon(r))
 def test_empty_vs_absent(self):
  b=[{'secret-items':[]}];a=[{}];q=pair(b,a,policy(coverage=fr(0,1)),rr=dict(min=0,max=0),oc=dict(min=0,max=0));r=self.check(q,b,a)
  self.assertEqual(r['clauses'][1]['transition'],'became_withheld_from_met');self.assertEqual(r['count_deltas']['empty_arrays'],-1)
 def test_strict_rejected(self):
  b=[{'secret-items':[{'a':1}]}];q=pair(b,b,policy('strict_no_rejected'),araw=enc(b)+b'\n\xff\n');r=self.check(q,b,b)
  self.assertEqual(r['overall_transition'],'became_withheld_from_met');self.assertEqual(r['count_deltas']['rejected_physical_lines'],1)
 def test_floor_and_wide_outer(self):
  b=[{'secret-items':[{'a':1}]},{'secret-items':[{'a':2}]}];a=[{'secret-items':[{'a':3}]}]
  raw=canon(dict(doc=json.dumps(a[0]),irrelevant=-int('9'*512)))+b'\r\n';q=pair(b,a,policy(minimum=2),araw=raw);r=self.check(q,b,a)
  self.assertEqual(r['clauses'][1]['transition'],'became_withheld_from_met');self.assertEqual(r['clauses'][1]['rate_delta'],fr(0,1))
 def test_explicit_selected_side(self):
  b=[{'secret-items':[{'a':1}]}];a=[{}];x=er(a,b);y=er(b,a);q=dict(before=side(x,'after'),after=side(y,'after'),contract=policy());r=self.check(q,b,a);self.assertEqual(r['clauses'][0]['transition'],'definite_regression')
 def test_refusals(self):
  q=sample()
  for f in [lambda z:z['before'].update(stdout_sha256='0'*64),lambda z:z['before'].update(selected_side='unknown'),lambda z:z['contract'].update(min_reached_arrays=0),lambda z:z['contract'].update(min_both_within_array_fraction=fr(2,1))]:
   x=copy.deepcopy(q);f(x);p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  x=copy.deepcopy(q);x['after']=side(er([{'secret-items':[]}],[{'secret-items':[]}],rr=dict(min=0,max=0),oc=dict(min=0,max=0)),'after');p=call(ENTRY,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
  for raw in (b'{"a":1,"a":2}',b'\xff',b'{"a":1.0}'):
   p=call(ENTRY,raw=raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_bound(self):
  rng=random.Random(1506);path=[{'key':'groups'},{'any_index':True},{'key':'items'}]
  for _ in range(4):
   b=[{'groups':[{'items':rng.choice([[],[{}],[None],False])} for _ in range(3)]}];a=[{'groups':[{'items':rng.choice([[],[{}],[True],None])} for _ in range(3)]}]
   self.check(pair(b,a,path=path),b,a)
  b=[{'secret-items':[{'a':1}]*1000}];self.check(pair(b,b,rr=dict(min=1000,max=1000),oc=dict(min=1000,max=1000)),b,b)
 def test_pins(self):
  q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
