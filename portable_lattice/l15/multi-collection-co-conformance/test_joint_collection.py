import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'joint_collection.py'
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

STATES=('met','not_met','withheld')
def pair(b,a,paths=None,ranges=None,braw=None,araw=None,policy='accepted_only'):
 paths=paths or [[{'key':'left'}],[{'key':'right'}]]
 ranges=ranges or [dict(min=1,max=1)]*2
 qs=[er(b,a,braw,araw,path,ranges[i],ranges[i]) for i,path in enumerate(paths)]
 return dict(left=dict(request=qs[0],stdout_sha256=digest(E,qs[0])),right=dict(request=qs[1],stdout_sha256=digest(E,qs[1])),rejected_policy=policy)
def reached(v,path):
 if not path:return [v]
 s=path[0]
 if 'key' in s:return reached(v[s['key']],path[1:]) if type(v) is dict and s['key'] in v else []
 cells=v if type(v) is list else []
 if 'index' in s:return reached(cells[s['index']],path[1:]) if s['index']<len(cells) else []
 return [u for x in cells for u in reached(x,path[1:])]
def status(d,p,rr,oc):
 a=[x for x in reached(d,p) if type(x) is list]
 if not a:return 'withheld'
 return 'met' if all(rr['min']<=len(z)<=rr['max'] and oc['min']<=sum(type(x) is dict for x in z)<=oc['max'] for z in a) else 'not_met'
def oracle(docs,q):
 m={x:{y:0 for y in STATES} for x in STATES}
 for d in docs:
  a,b=[status(d,r['request']['collection_path'],r['request']['raw_cardinality'],r['request']['object_cardinality']) for r in (q['left'],q['right'])]
  m[a][b]+=1
 return m
def sample():
 b=[{'left':[{}],'right':[{}]},{'left':[],'right':[]}];a=[{'left':[{}],'right':[]},{'left':[],'right':[{}]}];return b,a,pair(b,a)
def wildcard_sample():
 # Two distinct ranges: exactly two raw items, exactly one eligible object.
 # Each reached collection is counted; one failed array blocks document met.
 pass_array=[{},None];raw_fail=[{}];object_fail=[{},{}]
 b=[{'groups':[{'items':pass_array},{'items':raw_fail},{}],'right':[{}]},
    {'groups':[{'items':object_fail},{'items':pass_array},{'items':None}],'right':[{}]},
    {'groups':[{'items':pass_array},{}],'right':[]},
    {'groups':[{'items':pass_array},{}],'right':[]},  # repeated accepted document, distinct physical occurrence
    {'groups':[{},False],'right':[{}]}]
 a=[{'groups':[{'items':pass_array},{'items':pass_array},{}],'right':[{}]},
    {'groups':[{'items':object_fail},{'items':pass_array},{'items':None}],'right':[]},
    {'groups':[{'items':pass_array},{}],'right':[{}]},
    {'groups':[{'items':pass_array},{}],'right':[{}]},
    {'groups':[{},False],'right':[]}]
 x=er(b,a,path=[{'key':'groups'},{'any_index':True},{'key':'items'}],rr=dict(min=2,max=2),oc=dict(min=1,max=1))
 y=er(b,a,path=[{'key':'right'}],rr=dict(min=1,max=1),oc=dict(min=1,max=1))
 q=dict(left=dict(request=x,stdout_sha256=digest(E,x)),right=dict(request=y,stdout_sha256=digest(E,y)),rejected_policy='accepted_only')
 return b,a,q
class Tests(unittest.TestCase):
 def check(self,b,a,q):
  r=actual(ENTRY,q)
  for label,docs in [('before',b),('after',a)]:
   x=r['sides'][label];m=oracle(docs,q);self.assertEqual(x['joint_counts'],m)
   self.assertEqual(x['accepted_documents'],len(docs));n=sum(m[i][j] for i in STATES[:2] for j in STATES[:2]);self.assertEqual(x['both_observed_documents'],n)
   expected=dict(numerator=m['met']['met'],denominator=n) if n and x['qualification']=='observed' else None
   self.assertEqual(x['both_met_fraction'],expected)
  return r
 def test_equal_marginal_nonoverlap(self):
  b,a,q=sample();r=self.check(b,a,q);self.assertEqual(r['sides']['before']['marginals'],r['sides']['after']['marginals']);self.assertEqual(r['sides']['before']['joint_counts']['met']['met'],1);self.assertEqual(r['sides']['after']['joint_counts']['met']['met'],0)
 def test_empty_absent_wrong_null(self):
  b=[{'left':[],'right':[]},{'right':False},{'left':None}];a=[{}, {'left':[],'right':None}]
  r=self.check(b,a,pair(b,a,ranges=[dict(min=0,max=0)]*2));self.assertEqual(r['sides']['before']['joint_counts']['met']['met'],1);self.assertIsNone(r['sides']['after']['both_met_fraction'])
 def test_literal_typed_paths(self):
  b=[{'0':[{}],'nested':[[{}]]}];a=[{'0':None,'nested':[[]]}];q=pair(b,a,paths=[[{'key':'0'}],[{'key':'nested'},{'index':0}]]);self.check(b,a,q)
 def test_rejected_policy_and_wide_outer(self):
  b=[{'left':[{}],'right':[{}]}];raw=canon(dict(doc=json.dumps(b[0]),irrelevant=-int('9'*512)))+b'\r\n\xff\n'
  q=pair(b,b,braw=raw,policy='strict_no_rejected');r=self.check(b,b,q);self.assertEqual(r['sides']['before']['qualification'],'withheld');self.assertEqual(r['sides']['before']['rejected_physical_lines'],1);self.assertEqual(r['sides']['after']['qualification'],'observed')
 def test_refuse_stale_same_path_roster(self):
  b,a,q=sample()
  for x in (dict(q,left=dict(q['left'],stdout_sha256='0'*64)),dict(q,right=q['left']),dict(q,right=pair(a,b)['right']),dict(q,rejected_policy='guess')):
   r=call(ENTRY,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_no_raw_or_coords(self):
  b=[{'secret-left':[{}],'secret-right':[{}]}];q=pair(b,b,paths=[[{'key':'secret-left'}],[{'key':'secret-right'}]]);r=self.check(b,b,q);self.assertNotIn(b'secret-left',canon(r));self.assertNotIn(b'physical_line_sha256',canon(r))
 def test_zero_and_bounds(self):
  self.check([],[],pair([],[]));b=[{'left':[{}]*1000,'right':[{}]*1000}];self.check(b,b,pair(b,b,ranges=[dict(min=1000,max=1000)]*2))
 def test_wildcard_multiple_arrays_nonvacuous(self):
  b,a,q=wildcard_sample();r=self.check(b,a,q)
  self.assertEqual(r['sides']['before']['marginals'],{'left':{'met':2,'not_met':2,'withheld':1},'right':{'met':3,'not_met':2,'withheld':0}})
  self.assertEqual(r['sides']['after']['marginals'],{'left':{'met':3,'not_met':1,'withheld':1},'right':{'met':3,'not_met':2,'withheld':0}})
  self.assertEqual(r['sides']['before']['both_observed_documents'],4);self.assertEqual(r['sides']['before']['both_met_documents'],0)
  self.assertEqual(r['sides']['after']['both_observed_documents'],4);self.assertEqual(r['sides']['after']['both_met_documents'],3)
  self.assertEqual(r['sides']['before']['accepted_documents'],r['sides']['after']['accepted_documents']);self.assertEqual(r['sides']['before']['accepted_documents'],5)
  # Direct producer checks: per-array failures count once; missing/null/wrong paths
  # are not arrays and don't count as met or contribute to cardinality totals.
  report=actual(E,q['left']['request'])
  for label,docs,expected in [('before',b,(6,4,1,1,2)),('after',a,(6,5,0,1,3))]:
   out=report['sides'][label];arrays=[v for d in docs for v in reached(d,q['left']['request']['collection_path']) if type(v) is list]
   self.assertEqual(out['array_count'],len(arrays));self.assertEqual(out['accepted_documents'],5)
   self.assertEqual((out['array_count'],out['both_within_arrays'],out['raw_cardinality_counts']['below_min'],out['object_cardinality_counts']['above_max'],out['document_counts']['documents_with_every_array_both_within']),expected)
   self.assertGreater(out['collection_path_failures']['missing_key'],0);self.assertGreater(out['collection_path_failures']['wrong_kind_intermediate'],0);self.assertGreater(out['terminal_type_counts']['null'],0)
 def test_dependency_preactivation(self):
  _,_,q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  for row in pins:
   with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);marker=d/'marker'
    for rel in [r['path'] for r in pins]+[str(ENTRY.relative_to(ROOT))]:
     f=d/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
    (d/row['path']).write_text(f'from pathlib import Path\nPath({str(marker)!r}).write_text("activated")\n')
    p=call(d/ENTRY.relative_to(ROOT),q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
