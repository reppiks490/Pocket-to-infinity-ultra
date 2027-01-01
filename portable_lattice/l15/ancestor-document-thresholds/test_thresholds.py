import base64,hashlib,json,subprocess,sys,unittest,copy,random,shutil,tempfile
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];G=HERE.parent/'ancestor-context-support/ancestor.py';C=HERE.parent/'source-bound-joint/source_bound.py';CLI=HERE/'thresholds.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q),capture_output=True,timeout=180)
def invoke(p,q):
 x=call(p,q);assert x.returncode==0,x.stderr;return x.stdout
def chunk(b,o):return dict(offset=o,length=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def resume(raw):
 n=len(raw)//2;a,b=raw[:n],raw[n:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=json.loads(invoke(ROOT/'portable_lattice/l16/stream-resume/stream_resume.py',dict(operation='checkpoint',prefix=pre)))
 return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,n)] if b else [])
def docs(patterns):
 return [dict(groups=[dict(rows=[dict(a=1)]*k+[{}]*(2-k)) for k in group]) for group in patterns]
def encode(ds):return b'\n'.join(canon(dict(doc=canon(d).decode())) for d in ds)
def bind(before,after,thresholds=None):
 c=dict(before_resume=resume(before),after_resume=resume(after),document_field='doc',parent_path=[dict(key='groups'),dict(any_index=True),dict(key='rows'),dict(any_index=True)],child_contracts=[dict(key='a',allowed_kind='integer',required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=['a'],mode='present'))
 g=dict(c_request=c,c_stdout_sha256=sha(invoke(C,c)),ancestor_prefix_length=2)
 return dict(g_request=g,g_stdout_sha256=sha(invoke(G,g)),thresholds=thresholds or [dict(min_count=3,min_fraction=None)])
class Test(unittest.TestCase):
 def check(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));return json.loads(p.stdout)
 def test_identical_pooled_hist_different_threshold(self):
  b=docs([[2,2,0,0,0],[1,1,1,1,0]]);a=docs([[2,1,1,0,0],[2,1,1,0,0]])
  q=bind(encode(b),encode(a));g=json.loads(invoke(G,q['g_request']))
  self.assertEqual(g['sides']['before']['ancestor_histogram'],g['sides']['after']['ancestor_histogram'])
  r=self.check(q);self.assertEqual([r['sides'][s]['thresholds'][0]['qualifying_documents'] for s in ('before','after')],[1,2])
 def test_empty_and_fraction(self):
  before=[{},dict(groups=[None,{},dict(rows=[{}])]),dict(groups=[dict(rows=[dict(a=1)]),dict(rows=[{}])])]
  q=bind(encode(before),b'', [dict(min_count=None,min_fraction=dict(numerator=1,denominator=2)),dict(min_count=None,min_fraction=dict(numerator=0,denominator=1))])
  r=self.check(q);self.assertEqual([x['qualifying_documents'] for x in r['sides']['before']['thresholds']],[1,2]);self.assertEqual(r['sides']['before']['documents_without_eligible_ancestor'],1);self.assertIsNone(r['sides']['after']['thresholds'][0]['rate'])
 def test_invalid(self):
  q=bind(encode(docs([[1]])),b'')
  for bad in ([],[dict(min_count=True,min_fraction=None)],[dict(min_count=None,min_fraction=None)],[dict(min_count=None,min_fraction=dict(numerator=2,denominator=1))]):
   v=copy.deepcopy(q);v['thresholds']=bad;p=call(CLI,v);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q['g_stdout_sha256']='0'*64;p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_seeded_direct_threshold_oracle(self):
  rng=random.Random(71)
  for _ in range(6):
   patterns=[[rng.randrange(3) for j in range(rng.randrange(5))] for i in range(3)]
   t=[dict(min_count=2,min_fraction=None),dict(min_count=None,min_fraction=dict(numerator=1,denominator=2)),dict(min_count=1,min_fraction=dict(numerator=2,denominator=3))]
   q=bind(encode(docs(patterns)),b'',t);r=self.check(q)["sides"]["before"];h=Counter((len(row),sum(v>0 for v in row)) for row in patterns)
   self.assertEqual({(x["eligible_ancestors"],x["qualifying_ancestors"]):x["document_count"] for x in r["document_histogram"]},h)
   masks=Counter()
   for (n,k),v in h.items():
    if n:masks[(k>=2,2*k>=n,k>=1 and 3*k>=2*n)]+=v
   self.assertEqual({tuple(x["satisfied"]):x["document_count"] for x in r["pattern_counts"]},masks)
 def test_exact_prefix_boundary_and_rejected(self):
  q=bind(encode([dict(groups=[{}]*1000)])+b'\r\n\n',b'', [dict(min_count=None,min_fraction=dict(numerator=0,denominator=1))])
  r=self.check(q)["sides"]["before"];self.assertEqual(r["accepted_documents"],1);self.assertEqual(r["rejected_lines"],1);self.assertEqual(r["documents_without_eligible_ancestor"],1);self.assertIsNone(r["thresholds"][0]["rate"])
 def test_four_threshold_boundary(self):
  q=bind(encode(docs([[1,0]])),b'',[dict(min_count=i,min_fraction=None) for i in range(1,5)])
  self.assertEqual([x["qualifying_documents"] for x in self.check(q)["sides"]["before"]["thresholds"]],[1,0,0,0]);q["thresholds"].append(dict(min_count=5,min_fraction=None));self.assertEqual(call(CLI,q).returncode,2)
 def test_pin_gates(self):
  q=bind(encode(docs([[1]])),b'')
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);shutil.copytree(ROOT/"portable_lattice",root/"portable_lattice")
   c=root/"portable_lattice/l15/ancestor-document-thresholds/thresholds.py"
   for rel in ("l15/ancestor-context-support/ancestor.py","l15/nested_shape.py","l15/parent-context/parent_context.py","l15/parent-joint-support/joint_support.py","l15/source-bound-joint/source_bound.py","l16/chunk-stream/stream_quarantine.py","l16/quarantine.py","l16/stream-resume/stream_resume.py"):
    p=root/"portable_lattice"/rel;b=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(c,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
