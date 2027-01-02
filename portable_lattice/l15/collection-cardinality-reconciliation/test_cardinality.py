"""Direct physical line/typed parent witness count oracle and actual producer checkpoints."""
from pathlib import Path
import base64,collections,hashlib,itertools,json,random,subprocess,sys,unittest,copy,tempfile,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'collection_cardinality.py';RESUME=ROOT/'portable_lattice/l16/stream-resume/stream_resume.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def invoke(path,q):
    r=call(path,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def chunk(data,offset):return dict(offset=offset,length=len(data),sha256=sha(data),base64=base64.b64encode(data).decode())
def resume(raw,seam):
    a,b=raw[:seam],raw[seam:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
    cp=invoke(RESUME,dict(operation='checkpoint',prefix=pre))
    return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,seam)] if b else [])
def enc(v,ending=b'\n'):return json.dumps({'doc':json.dumps(v,ensure_ascii=False,separators=(',',':'))},ensure_ascii=False,separators=(',',':')).encode()+ending
def contract(k,required=True,nullable=False,kind='integer',cardinality=None):return dict(key=k,allowed_kind=kind,required=required,nullable=nullable,cardinality=cardinality)
def make(raw1,raw2,cs=None,path=None,keys=None,mode='present',seam1=None,seam2=None):
    b=resume(raw1,len(raw1)//2 if seam1 is None else seam1);a=resume(raw2,len(raw2)//2 if seam2 is None else seam2)
    return dict(before_resume=b,after_resume=a,document_field='doc',parent_path=[{'key':'rows'},{'any_index':True}] if path is None else path,child_contracts=[contract(k) for k in 'abc'] if cs is None else cs,witness_subset=dict(keys=list('abc') if keys is None else keys,mode=mode))
def result(q):return invoke(CLI,q)
def physical(raw):
    parts=raw.split(b'\n');return [p+b'\n' for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
def parents(v,path):
    if not path:return [v] if type(v) is dict else []
    s=path[0]
    if 'key' in s:return parents(v[s['key']],path[1:]) if type(v) is dict and s['key'] in v else []
    if type(v) is not list:return []
    if 'index' in s:return parents(v[s['index']],path[1:]) if s['index']<len(v) else []
    return [p for child in v for p in parents(child,path[1:])]
def condition(p,c,m):
    k=c['key']
    if m=='present':return k in p
    if m=='nonnull':return k in p and p[k] is not None
    if k not in p:return not c['required']
    v=p[k]
    if v is None:return c['nullable']
    kind={'integer':int,'boolean':bool,'real':float,'string':str,'object':dict,'array':list}[c['allowed_kind']]
    return type(v) is kind and (c['cardinality'] is None or c['cardinality']['min']<=len(v)<=c['cardinality']['max'])

C=ROOT/'portable_lattice/l15/source-bound-joint/source_bound.py'
A=ROOT/'portable_lattice/l15/parent-context/parent_context.py'
PATH=[{'key':'groups'},{'any_index':True},{'key':'items'}]
def raw(docs):return b''.join(enc(x,b'\r\n' if i<len(docs)-1 else b'') for i,x in enumerate(docs))
def digest(path,q):
 p=call(path,q);assert p.returncode==0 and not p.stderr,p.stderr;return sha(p.stdout)
def bind(b,a,rawb=None,rawa=None,path=None,raw_range=None,obj_range=None,cs=None,keys=None,mode='present'):
 path=PATH if path is None else path;raw_range={'min':3,'max':4} if raw_range is None else raw_range;obj_range={'min':2,'max':2} if obj_range is None else obj_range
 c=make(raw(b) if rawb is None else rawb,raw(a) if rawa is None else rawa,cs=[contract('a')] if cs is None else cs,keys=['a'] if keys is None else keys,path=path+[{'any_index':True}],mode=mode)
 ar=dict(before=b,after=a,parent_path=path,parent_kind='array',child_contracts=[],parent_cardinality=raw_range,co_occurrence=None)
 return dict(nested_request=c,nested_stdout_sha256=digest(C,c),collection_path=path,raw_cardinality=raw_range,object_cardinality=obj_range,array_context_stdout_sha256=digest(A,ar))
def sample():
 b=[{'groups':[{'items':[{'a':1},None]},{'items':[{'a':2},{'a':3},False,0]}]}]
 a=[{'groups':[{'items':[{'a':1},{'a':2}]},{'items':[{'a':3},None,False,0]}]}]
 return b,a
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'"groups"',r.stdout);self.assertNotIn(b'"items"',r.stdout);return json.loads(r.stdout)
 def test_same_margins_distinct_joint_contract(self):
  b,a=sample();q=bind(b,a);r=self.good(q)
  x,y=r['sides']['before'],r['sides']['after']
  self.assertEqual(x['raw_cardinality_counts'],y['raw_cardinality_counts'])
  self.assertEqual(x['object_cardinality_counts'],y['object_cardinality_counts'])
  self.assertEqual(x['cardinality_joint']['within']['within'],1)
  self.assertEqual(y['cardinality_joint']['within']['within'],0)
  self.assertEqual(x['cardinality_joint']['below_min']['below_min'],1)
  self.assertEqual(y['cardinality_joint']['below_min']['below_min'],0)

 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_missing_null_empty_wrong_collection(self):
  docs=[{'groups':[{}, {'items':None},{'items':False},{'items':[]},{'items':[None,1,True,1.0,{},[]]}]}, {}, {'groups':None}, {'groups':[]}]
  r=self.good(bind(docs,docs,raw_range={'min':0,'max':6},obj_range={'min':0,'max':1}))['sides']['before']
  self.assertEqual(r['collection_path_failures']['missing_key'],2);self.assertEqual(r['collection_path_failures']['null_intermediate'],1);self.assertEqual(r['collection_path_failures']['empty_wildcard'],1)
  self.assertEqual(r['terminal_type_counts']['null'],1);self.assertEqual(r['terminal_type_counts']['boolean'],1);self.assertEqual(r['array_count'],2);self.assertEqual(r['empty_arrays'],1)
  self.assertEqual(r['item_type_counts'],dict(object=1,array=1,null=1,boolean=1,integer=1,real=1,string=0))
 def test_root_array_and_no_vacuous_every(self):
  b=[[],[{},{}],None,False];r=self.good(bind(b,b,path=[],raw_range={'min':0,'max':2},obj_range={'min':0,'max':2}))['sides']['before']
  self.assertEqual(r['array_count'],2);self.assertEqual(r['document_counts']['documents_with_every_array_both_within'],2);self.assertEqual(r['document_counts']['documents_without_array'],2)
  self.assertEqual(r['every_reached_array_both_within_document_fraction'],dict(numerator=2,denominator=2))
 def test_typed_literal_path_and_child_conditions(self):
  b=[{'x.y':{'0':[[{'a':True,'b':None},{'a':1,'b':None},{'a':1.0}]]}}]
  path=[{'key':'x.y'},{'key':'0'},{'index':0}]
  r=self.good(bind(b,b,path=path,cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode='conform',raw_range={'min':3,'max':3},obj_range={'min':3,'max':3}))['sides']['before']
  self.assertEqual(r['array_count'],1);self.assertEqual(r['eligible_object_items'],3);self.assertEqual(r['qualifying_object_items'],1);self.assertEqual(r['both_within_arrays'],1)
  # Outer accepted scalar envelope can contain wider irrelevant integers;
  # only the selected encoded JSON doc is subject to nested portable limits.
  envelope=canon(dict(doc=json.dumps(b[0],separators=(',',':')),ignored=9007199254740992))+b'\n'
  q=bind(b,b,rawb=envelope,rawa=envelope,path=path,cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode='conform',raw_range={'min':3,'max':3},obj_range={'min':3,'max':3})
  self.assertEqual(self.good(q)['sides']['before'],r)
  envelope=canon(dict(doc=json.dumps(b[0],separators=(',',':')),ignored=-int('9'*512)))+b'\n'
  q=bind(b,b,rawb=envelope,rawa=envelope,path=path,cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode='conform',raw_range={'min':3,'max':3},obj_range={'min':3,'max':3})
  self.assertEqual(self.good(q)['sides']['before'],r)
 def test_rejected_empty_zero_denominator(self):
  r=self.good(bind([],[],rawb=b'\n\xff\n',rawa=b''))['sides']
  self.assertEqual(r['before']['rejected_physical_lines'],2)
  for v in r.values():
   self.assertEqual(v['array_count'],0);self.assertIsNone(v['both_within_array_fraction']);self.assertIsNone(v['every_reached_array_both_within_document_fraction'])
 def test_seeded_recursive_matrix_oracle(self):
  rng=random.Random(1505)
  def scan(v,path):
   if not path:return [v]
   x,*tail=path
   if 'key' in x:return scan(v[x['key']],tail) if type(v) is dict and x['key'] in v else []
   if type(v) is not list:return []
   if 'index' in x:return scan(v[x['index']],tail) if x['index']<len(v) else []
   return [a for z in v for a in scan(z,tail)]
  def cls(n,b):return 'below_min' if n<b['min'] else 'above_max' if n>b['max'] else 'within'
  for _ in range(5):
   docs=[{'groups':[{'items':[rng.choice([None,True,1,1.0,{}, {'a':1},[]]) for z in range(rng.randrange(5))]} for i in range(rng.randrange(4))]} for j in range(4)]
   q=bind(docs,docs);r=self.good(q)['sides']['before'];x=q['raw_cardinality'];y=q['object_cardinality']
   expected=collections.Counter();n=k=0
   for d in docs:
    for a in scan(d,PATH):
     if type(a) is list:
      objs=[z for z in a if type(z) is dict];n+=len(objs);k+=sum('a' in z for z in objs);expected[cls(len(a),x),cls(len(objs),y)]+=1
   self.assertEqual(r['cardinality_joint'],{a:{b:expected[a,b] for b in ('below_min','within','above_max')} for a in ('below_min','within','above_max')})
   self.assertEqual((r['eligible_object_items'],r['qualifying_object_items']),(n,k))
 def test_actual_1000_item_boundary(self):
  b=[{'items':[{} for _ in range(1000)]}]
  r=self.good(bind(b,[],path=[{'key':'items'}],raw_range={'min':1000,'max':1000},obj_range={'min':1000,'max':1000}))['sides']['before']
  self.assertEqual(r['raw_items'],1000);self.assertEqual(r['eligible_object_items'],1000);self.assertEqual(r['both_within_arrays'],1)
 def test_wrong_path_stale_contract_and_seven_pin_gates(self):
  b,a=sample();q=bind(b,a)
  for fn in [lambda x:x.update(nested_stdout_sha256='0'*64),lambda x:x.update(array_context_stdout_sha256='0'*64),lambda x:x.update(collection_path=[]),lambda x:x.update(raw_cardinality={'min':5,'max':2}),lambda x:x.update(object_cardinality={'min':False,'max':2}),lambda x:x.update(object_cardinality={'min':0,'max':1001})]:
   z=copy.deepcopy(q);fn(z);self.bad(z)
  for wire in (b'{"collection_path":[],"collection_path":[]}',b'{"x":-0}',b'{"x":1.0}',b' '*(2*1048576+4097)):
   r=call(CLI,raw=wire);self.assertEqual((r.returncode,r.stdout),(2,b''))
  deps=json.loads((HERE/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),7)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b' '*(len(b)-len(code)));r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
if __name__=='__main__':unittest.main()

