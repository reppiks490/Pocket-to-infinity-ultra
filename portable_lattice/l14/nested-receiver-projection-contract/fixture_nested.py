import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=ROOT/'portable_lattice/l15/multi-collection-co-conformance/joint_collection.py'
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
