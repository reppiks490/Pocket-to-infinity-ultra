import copy,hashlib,itertools,json,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;I=HERE.parent/'declared-binding-check/binding_check.py';CLI=HERE/'continuity.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q),capture_output=True,timeout=240)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return r.stdout
def bind(after, before=None, values=None, transform=None):
 before=before or [[1,1,2],[2,2],[3,3]];values=values or ['T1','T2','T3','T4']
 children=[dict(cid='child'+str(i),ref='k'+str(i)) for i in range(3)]
 def snap(groups):
  return dict(bridges=[dict(bid='b'+str(i)+'-'+str(j),k='k'+str(i),target=v) for i,vs in enumerate(groups) for j,v in enumerate(vs)],parents=[dict(k=i+1,pid=v) for i,v in enumerate(values)])
 imp=dict(children=children,child_identity_keys=['cid'],terminal_identity_keys=['pid'],child_keys=['ref'],bridge_keys=['k'],bridge_parent_keys=['target'],parent_keys=['k'],before=snap(before),after=snap(after))
 if transform:transform(imp)
 def p(x):return HERE.parent/x
 c=dict(impact=imp,impact_sha256=sha(actual(p('chain-impact/chain_impact.py'),imp).rstrip(b'\n')),bridge_identity_keys=['bid'])
 d=dict(explanation=c,explanation_sha256=sha(actual(p('ambiguity-explanation/ambiguity_explanation.py'),c).rstrip(b'\n')))
 ids=[sha(canon([['string',x['cid']]])) for x in children]
 e=dict(delta=d,delta_sha256=sha(actual(p('candidate-delta/candidate_delta.py'),d).rstrip(b'\n')),pairs=[list(x) for x in itertools.combinations(ids,2)])
 f=dict(overlap=e,overlap_sha256=sha(actual(p('candidate-overlap/overlap.py'),e).rstrip(b'\n')),group=ids)
 g=dict(group_request=f,f_stdout_sha256=sha(actual(p('group-candidate-support/group.py'),f)))
 h=dict(feasibility_request=g,g_stdout_sha256=sha(actual(p('distinct-terminal-feasibility/feasibility.py'),g)),minimum_shared=0,maximum_shared=3)
 i=dict(profile_request=h,h_stdout_sha256=sha(actual(p('shared-terminal-count-profile/profile.py'),h)),side='before',bindings=[dict(child_identity_sha256=x,terminal_identity_values=[values[k]]) for k,x in enumerate(ids)])
 return dict(binding_request=i,i_stdout_sha256=sha(actual(I,i)))
class Test(unittest.TestCase):
 def check(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'"T1"',p.stdout);self.assertNotIn(b'child_identity_sha256',p.stdout);return json.loads(p.stdout)
 def test_same_support(self):
  r=self.check(bind([[1,1,2],[2,2],[3,3]]));self.assertEqual(r['classification'],'binding_still_candidate');self.assertEqual(r['support_categories']['exact_same_support'],3);self.assertEqual(r['support_edge_counts']['retained'],6)
 def test_partial_retention(self):
  r=self.check(bind([[2,1,1],[2,2],[3,3]]));self.assertEqual(r['support_categories']['changed_with_retained_support'],1);self.assertEqual(r['support_edge_counts'],dict(before=6,after=6,retained=5,lost=1,added=1))
 def test_replaced_support(self):
  r=self.check(bind([[2,2,1],[2,2],[3,3]]));self.assertEqual(r['classification'],'binding_still_candidate');self.assertEqual(r['support_categories']['all_support_replaced'],1);self.assertEqual(r['support_edge_counts'],dict(before=6,after=5,retained=4,lost=2,added=1))
 def test_lost_even_other_feasible(self):
  r=self.check(bind([[4,4,2],[2,2],[3,3]]));self.assertEqual(r['classification'],'binding_not_candidate_after');self.assertEqual(r['support_categories']['terminal_no_longer_candidate'],1);self.assertIsNone(r['after_i_stdout_sha256']);self.assertTrue(r['after_full_feasible'])
 def test_withheld(self):
  i=json.loads((HERE/'base-withheld.json').read_bytes());i['side']='before';q=dict(binding_request=i,i_stdout_sha256=sha(actual(I,i)));r=self.check(q);self.assertEqual(r['classification'],'withheld');self.assertIsNone(r['support_categories'])
 def test_wrong_side_or_pin(self):
  q=bind([[1,1,2],[2,2],[3,3]]);q['binding_request']['side']='after';self.assertEqual(call(CLI,q).returncode,2)
  q['binding_request']['side']='before';q['i_stdout_sha256']='0'*64;self.assertEqual(call(CLI,q).returncode,2)
 def test_order_is_not_identity(self):
  def permute(imp):
   imp["after"]["bridges"].reverse();imp["after"]["parents"].reverse()
  r=self.check(bind([[1,1,2],[2,2],[3,3]],transform=permute));self.assertEqual(r["support_categories"]["exact_same_support"],3);self.assertEqual(r["support_edge_counts"]["retained"],6)
 def test_typed_bridge_identity_and_signed_zero(self):
  def typed(imp):
   for side in ("before","after"):
    imp[side]["bridges"][0]["bid"]=False;imp[side]["bridges"][1]["bid"]=0.0 if side=="before" else -0.0
   imp["after"]["bridges"][0]["bid"]=0
  r=self.check(bind([[1,1,2],[2,2],[3,3]],transform=typed));self.assertEqual(r["support_categories"]["all_support_replaced"],1);self.assertEqual(r["support_edge_counts"],dict(before=6,after=6,retained=4,lost=2,added=2))
 def test_dependency_gates(self):
  q=bind([[1,1,2],[2,2],[3,3]])
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);shutil.copytree(HERE.parent,root/"portable_lattice/l07")
   cli=root/"portable_lattice/l07/declared-binding-path-continuity/continuity.py"
   for rel in ("ambiguity-explanation/ambiguity_explanation.py","candidate-delta/candidate_delta.py","candidate-overlap/overlap.py","chain-impact/chain_impact.py","foreign_key_audit.py","group-candidate-support/group.py","distinct-terminal-feasibility/feasibility.py","typed-chain/typed_chain.py","shared-terminal-count-profile/profile.py","declared-binding-check/binding_check.py"):
    p=root/"portable_lattice/l07"/rel;b=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
