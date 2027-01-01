import base64,copy,hashlib,json,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];A=HERE.parent/'ancestor-document-thresholds/thresholds.py';CLI=HERE/'admission.py';G=HERE.parent/'ancestor-context-support/ancestor.py';C=HERE.parent/'source-bound-joint/source_bound.py'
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
def simple(n,hit=True):
 return b'\n'.join(canon(dict(doc=canon(dict(groups=[dict(rows=[dict(a=1) if hit else {}])])).decode())) for _ in range(n))
def actual(before,after,thresholds=None):
 c=dict(before_resume=resume(before),after_resume=resume(after),document_field='doc',parent_path=[dict(key='groups'),dict(any_index=True),dict(key='rows'),dict(any_index=True)],child_contracts=[dict(key='a',allowed_kind='integer',required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=['a'],mode='present'))
 g=dict(c_request=c,c_stdout_sha256=sha(invoke(C,c)),ancestor_prefix_length=2)
 return dict(g_request=g,g_stdout_sha256=sha(invoke(G,g)),thresholds=thresholds or [dict(min_count=1,min_fraction=None)])
def bind(a=None,minimum=2,policy='strict_no_rejected',clauses=None):
 a=a or json.loads((HERE/'base-concentration.json').read_bytes())
 return dict(threshold_request=a,a_stdout_sha256=sha(invoke(A,a)),contract=dict(min_eligible_documents=minimum,rejected_policy=policy,clauses=clauses or [dict(target=0,min_qualifying_documents=1,min_fraction=dict(numerator=1,denominator=1))]))
class Test(unittest.TestCase):
 def check(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));return json.loads(p.stdout)
 def test_same_ratio_different_evidence_floor(self):
  r=self.check(bind(actual(simple(1),simple(2))));self.assertEqual(r['sides']['before']['classification'],'withheld');self.assertEqual(r['sides']['before']['withhold_reasons'],['below_minimum_eligible_documents']);self.assertEqual(r['sides']['after']['classification'],'satisfied');self.assertEqual(r['classification'],'withheld')
 def test_rejected_policy(self):
  a=actual(simple(2)+b'\n\n',simple(2));x=self.check(bind(a));y=self.check(bind(a,policy='accepted_only'))
  self.assertEqual(x['sides']['before']['withhold_reasons'],['rejected_rows_present']);self.assertEqual(y['classification'],'satisfied');self.assertEqual(y['sides']['before']['scope'],'accepted_documents_only')
 def test_actual_contract_failure(self):
  r=self.check(bind());self.assertEqual(r['sides']['before']['classification'],'not_satisfied');self.assertEqual(r['sides']['after']['classification'],'satisfied');self.assertEqual(r['classification'],'not_satisfied')
 def test_zero_not_vacuous(self):
  r=self.check(bind(json.loads((HERE/'base-empty.json').read_bytes()),minimum=0,clauses=[dict(target='all',min_qualifying_documents=0,min_fraction=dict(numerator=0,denominator=1))]));self.assertEqual(r['classification'],'withheld');self.assertIn('zero_eligible_documents',r['sides']['after']['withhold_reasons'])
 def test_bad_clause_and_hash(self):
  q=bind()
  for b in (dict(target=True),dict(target=9),dict(min_qualifying_documents=True),dict(min_fraction=dict(numerator=2,denominator=1))):
   v=copy.deepcopy(q);v['contract']['clauses'][0].update(b);p=call(CLI,v);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q['a_stdout_sha256']='0'*64;self.assertEqual(call(CLI,q).returncode,2)
 def test_marginals_vs_joint_contract(self):
  def rows(pairs):
   return b'\n'.join(canon(dict(doc=canon(dict(groups=[dict(rows=[dict(a=1) if j<k else {}]) for j in range(n)])).decode())) for n,k in pairs)
  a=actual(rows([(4,2),(1,1)]),rows([(2,2),(3,1)]),[dict(min_count=2,min_fraction=None),dict(min_count=None,min_fraction=dict(numerator=1,denominator=1))])
  rules=[dict(target=0,min_qualifying_documents=1,min_fraction=None),dict(target=1,min_qualifying_documents=1,min_fraction=None),dict(target='all',min_qualifying_documents=1,min_fraction=None)]
  q=bind(a,clauses=rules);r=self.check(q)
  self.assertEqual([x['qualifying_documents'] for x in r['sides']['before']['clauses']],[1,1,0]);self.assertEqual([x['qualifying_documents'] for x in r['sides']['after']['clauses']],[1,1,1])
  self.assertEqual([x['clause_satisfied'] for x in r['sides']['before']['clauses']],[True,True,False]);self.assertEqual(r['sides']['after']['classification'],'satisfied')
 def test_four_clause_boundary_and_duplicate(self):
  a=actual(simple(2),simple(2),[dict(min_count=1,min_fraction=None),dict(min_count=2,min_fraction=None),dict(min_count=None,min_fraction=dict(numerator=1,denominator=1)),dict(min_count=None,min_fraction=dict(numerator=0,denominator=1))])
  clauses=[dict(target=i,min_qualifying_documents=0,min_fraction=None) for i in range(4)]
  q=bind(a,clauses=clauses);self.assertEqual(self.check(q)['classification'],'satisfied')
  q['contract']['clauses'].append(dict(target='all',min_qualifying_documents=0,min_fraction=None));self.assertEqual(call(CLI,q).returncode,2)
  q['contract']['clauses'].pop();q['contract']['clauses'][1]['target']=0;self.assertEqual(call(CLI,q).returncode,2)
 def test_dependency_gates(self):
  q=bind()
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);shutil.copytree(ROOT/"portable_lattice",root/"portable_lattice")
   cli=root/"portable_lattice/l15/nested-support-admission/admission.py"
   for rel in ("l15/ancestor-document-thresholds/thresholds.py","l15/ancestor-context-support/ancestor.py","l15/nested_shape.py","l15/parent-context/parent_context.py","l15/parent-joint-support/joint_support.py","l15/source-bound-joint/source_bound.py","l16/chunk-stream/stream_quarantine.py","l16/quarantine.py","l16/stream-resume/stream_resume.py"):
    p=root/"portable_lattice"/rel;b=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
