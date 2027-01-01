import base64,copy,hashlib,json,pathlib,subprocess,sys,tempfile,unittest,shutil
P=pathlib.Path(__file__).resolve().parent;R=P.parents[2]
A='portable_lattice/l15/ancestor-document-thresholds/thresholds.py'
G='portable_lattice/l15/ancestor-context-support/ancestor.py'
C='portable_lattice/l15/source-bound-joint/source_bound.py'
B='portable_lattice/l16/stream-resume/stream_resume.py'
OWN='portable_lattice/l15/paired-ancestor-document-support/joint.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def call(p,q,root=R):return subprocess.run([sys.executable,'-I','-B',str(root/p)],input=canon(q),capture_output=True,timeout=240)
def invoke(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return r.stdout
def chunk(b,o):return dict(offset=o,length=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def resume(raw):
 n=len(raw)//2;a,b=raw[:n],raw[n:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=json.loads(invoke(B,dict(operation='checkpoint',prefix=pre)))
 return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,n)] if b else [])
def doc(a,b):
 # a and b presence over two distinct ancestor occurrences; every qualifying field also has parent-level existential presence.
 return dict(groups=[dict(rows=[{**({'a':1} if i<a else {}),**({'b':1} if i<b else {})}]) for i in range(2)])
def enc(ds,reject=False):
 raw=b'\r\n'.join(canon(dict(doc=canon(d).decode())) for d in ds)
 return raw+b'\r\n\n' if reject else raw
def bind(b,a,key,t=None,group='groups'):
 c=dict(before_resume=b,after_resume=a,document_field='doc',parent_path=[dict(key=group),dict(any_index=True),dict(key='rows'),dict(any_index=True)],child_contracts=[dict(key=key,allowed_kind='integer',required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=[key],mode='present'))
 g=dict(c_request=c,c_stdout_sha256=sha(invoke(C,c)),ancestor_prefix_length=2)
 v=dict(g_request=g,g_stdout_sha256=sha(invoke(G,g)),thresholds=t or [dict(min_count=2,min_fraction=None)])
 return dict(request=v,stdout_sha256=sha(invoke(A,v)),threshold_index=0)
def make(before=None,after=None,reject=False):
 b=resume(enc(before if before is not None else [doc(2,1),doc(1,2)],reject));a=resume(enc(after if after is not None else [doc(2,2),doc(1,1)],reject))
 return dict(left=bind(b,a,'a'),right=bind(b,a,'b'))
class Tests(unittest.TestCase):
 def ok(self,q):
  p=call(OWN,q);self.assertEqual(p.returncode,0,p.stderr);o=json.loads(p.stdout);self.assertEqual(o['request_sha256'],sha(canon(q)));return o
 def bad(self,q):
  p=call(OWN,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_parent_existential_not_threshold_joint(self):
  o=self.ok(make());b,a=(o['sides'][s] for s in ('before','after'))
  self.assertEqual((b['left_qualifying'],b['right_qualifying'],a['left_qualifying'],a['right_qualifying']),(1,1,1,1))
  self.assertEqual((b['joint_qualifying'],a['joint_qualifying']),(0,1))
  self.assertEqual(b['shared_eligible'],2);self.assertEqual(a['shared_eligible'],2)
 def test_rejected_and_no_eligible(self):
  o=self.ok(make([{}],[],True));b,a=(o['sides'][s] for s in ('before','after'))
  self.assertEqual(b['accepted_documents'],1);self.assertEqual(b['rejected_lines'],1);self.assertEqual(b['neither_eligible'],1)
  self.assertIsNone(b['joint_rate']);self.assertIsNone(a['joint_rate'])
 def test_direct_oracle(self):
  for aa,bb in [([(0,0),(1,2),(2,1)],[(2,2),(1,1)]), ([(2,0),(0,2)],[(0,0)]), ([(2,2)]*10,[(1,2)]*9)]:
   o=self.ok(make([doc(*x) for x in aa],[doc(*x) for x in bb]))
   for s,v in [('before',aa),('after',bb)]:
    self.assertEqual(o['sides'][s]['joint_qualifying'],sum(a==2 and b==2 for a,b in v));self.assertEqual(o['sides'][s]['shared_eligible'],len(v))
 def test_different_eligible_parent_paths(self):
  left=doc(2,0);right={'other':doc(0,2)['groups']};both={**left,**right};raw=enc([left,right,both,{}]);b=resume(raw);a=resume(b'')
  q=dict(left=bind(b,a,'a'),right=bind(b,a,'b',group='other'));o=self.ok(q)['sides']['before']
  self.assertEqual((o['shared_eligible'],o['left_only_eligible'],o['right_only_eligible'],o['neither_eligible']),(1,1,1,1));self.assertEqual((o['left_exclusive_qualifying'],o['right_exclusive_qualifying'],o['joint_qualifying']),(1,1,1))
 def test_fraction_and_threshold_index(self):
  q=make();b=q['left']['request']['g_request']['c_request'];q['left']=bind(b['before_resume'],b['after_resume'],'a',[dict(min_count=2,min_fraction=None),dict(min_count=None,min_fraction=dict(numerator=1,denominator=2))]);q['left']['threshold_index']=1
  o=self.ok(q);self.assertEqual(o['sides']['before']['joint_qualifying'],1)
 def test_refusal(self):
  q=make()
  for f in [lambda z:z['left'].update(stdout_sha256='0'*64),lambda z:z['right'].update(threshold_index=True),lambda z:z['right'].update(threshold_index=4),lambda z:z.update(right=copy.deepcopy(z['left']))]:
   z=copy.deepcopy(q);f(z);self.bad(z)
  z=copy.deepcopy(q);z['right']=make([doc(1,1)],[doc(1,1)])['right'];self.bad(z)
  p=subprocess.run([sys.executable,'-I','-B',str(R/OWN)],input=b'{"x":1,"x":2}',capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_dependency(self):
  q=make()
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);shutil.copytree(R/'portable_lattice',root/'portable_lattice');self.assertEqual(call(OWN,q,root).returncode,0)
   for rel in (A,C):
    p=root/rel;b=p.read_bytes();marker=root/'marker';p.write_bytes(('from pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode()+b)
    z=call(OWN,q,root);self.assertEqual((z.returncode,z.stdout),(2,b''));self.assertFalse(marker.exists());p.write_bytes(b);self.assertEqual(call(OWN,q,root).returncode,0)
if __name__=='__main__':unittest.main()
