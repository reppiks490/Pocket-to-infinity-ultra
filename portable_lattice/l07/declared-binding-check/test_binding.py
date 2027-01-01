import copy,hashlib,json,subprocess,sys,unittest,itertools,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;H=HERE.parent/'shared-terminal-count-profile/profile.py';CLI=HERE/'binding_check.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q),capture_output=True,timeout=180)
def bind(side='before',withheld=False):
 h=json.loads((HERE/('base-withheld.json' if withheld else 'base.json')).read_bytes())
 p=call(H,h);assert p.returncode==0,p.stderr
 ids=h['feasibility_request']['group_request']['group']
 bindings=None if withheld else [dict(child_identity_sha256=i,terminal_identity_values=['T'+str(j+1)]) for j,i in enumerate(ids)]
 return dict(profile_request=h,h_stdout_sha256=sha(p.stdout),side=side,bindings=bindings)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return r.stdout
def bind_custom(values,groups):
 n=len(groups);children=[dict(cid="child"+str(i),ref="k"+str(i)) for i in range(n)]
 parents=[dict(k=i,pid=v,slot="fixed") for i,v in enumerate(values)]
 bridges=[dict(k="k"+str(i),bid="bridge-"+str(i)+"-"+str(j),target=t) for i,g in enumerate(groups) for j,t in enumerate(g)]
 snap=dict(bridges=bridges,parents=parents)
 imp=dict(children=children,child_identity_keys=["cid"],terminal_identity_keys=["pid","slot"],child_keys=["ref"],bridge_keys=["k"],bridge_parent_keys=["target"],parent_keys=["k"],before=snap,after=snap)
 def p(s):return HERE.parent/s
 c=dict(impact=imp,impact_sha256=sha(actual(p("chain-impact/chain_impact.py"),imp).rstrip(b'\n')),bridge_identity_keys=["bid"])
 d=dict(explanation=c,explanation_sha256=sha(actual(p("ambiguity-explanation/ambiguity_explanation.py"),c).rstrip(b'\n')))
 ids=[sha(canon([["string",x["cid"]]])) for x in children]
 e=dict(delta=d,delta_sha256=sha(actual(p("candidate-delta/candidate_delta.py"),d).rstrip(b'\n')),pairs=[list(x) for x in itertools.combinations(ids,2)])
 f=dict(overlap=e,overlap_sha256=sha(actual(p("candidate-overlap/overlap.py"),e).rstrip(b'\n')),group=ids)
 g=dict(group_request=f,f_stdout_sha256=sha(actual(p("group-candidate-support/group.py"),f)))
 h=dict(feasibility_request=g,g_stdout_sha256=sha(actual(p("distinct-terminal-feasibility/feasibility.py"),g)),minimum_shared=0,maximum_shared=n)
 return dict(profile_request=h,h_stdout_sha256=sha(actual(H,h)),side="before",bindings=[dict(child_identity_sha256=i,terminal_identity_values=[values[g[0]],"fixed"]) for i,g in zip(ids,groups)])
class Test(unittest.TestCase):
 def check(self,q):
  p=call(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertNotIn(b'"T1"',p.stdout);self.assertNotIn(b'child_identity_sha256',p.stdout);return json.loads(p.stdout)
 def test_compared_valid_and_outside(self):
  a=self.check(bind());b=self.check(bind('after'))
  self.assertEqual(a['classification'],'valid_within_shared_interval');self.assertEqual(a['shared_terminal_count'],0)
  self.assertEqual(b['classification'],'valid_outside_shared_interval');self.assertEqual(b['shared_terminal_count'],1)
 def test_non_candidate_and_duplicate(self):
  q=bind();q['bindings'][0]['terminal_identity_values'],q['bindings'][1]['terminal_identity_values']=q['bindings'][1]['terminal_identity_values'],q['bindings'][0]['terminal_identity_values']
  p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
  q=bind('after');q['bindings'][0]['terminal_identity_values']=['T2'];p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_withheld_requires_null(self):
  q=bind(withheld=True);r=self.check(q);self.assertEqual(r['classification'],'withheld');self.assertIsNone(r['shared_terminal_count'])
  q['bindings']=bind()['bindings'];p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_roster_and_receipt_refusal(self):
  q=bind();q['bindings'][0]['child_identity_sha256']=q['bindings'][1]['child_identity_sha256'];self.assertEqual(call(CLI,q).returncode,2)
  q=bind();q['h_stdout_sha256']='0'*64;self.assertEqual(call(CLI,q).returncode,2)
 def test_typed_composite_and_signed_real_zero(self):
  q=bind_custom([False,0,0.0,-0.0],[[0,0],[1,1],[2,2],[3,3]])
  r=self.check(q);self.assertEqual(r["shared_terminal_count"],0)
  for i,v in enumerate([0,False,-0.0,0.0]):
   z=copy.deepcopy(q);z["bindings"][i]["terminal_identity_values"][0]=v
   p=call(CLI,z);self.assertEqual((p.returncode,p.stdout),(2,b''))
  z=copy.deepcopy(q);z["bindings"][0]["terminal_identity_values"].reverse();self.assertEqual(call(CLI,z).returncode,2)
 def test_full_256_terminal_cap(self):
  vals=["synthetic-"+str(i) for i in range(256)]
  # Four children share same bridge lookup; fixture helper normally creates distinct bridge rows.
  # At most 256 bridges so use 64 candidates per group, with four disjoint sets.
  groups=[list(range(i*64,(i+1)*64)) for i in range(4)]
  q=bind_custom(vals,groups);r=self.check(q);self.assertEqual(r["group_size"],4);self.assertEqual(r["shared_terminal_count"],0)
 def test_dependency_gates(self):
  q=bind()
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);shutil.copytree(HERE.parents[1]/"l07",root/"portable_lattice/l07")
   cli=root/"portable_lattice/l07/declared-binding-check/binding_check.py"
   for rel in ["ambiguity-explanation/ambiguity_explanation.py","candidate-delta/candidate_delta.py","candidate-overlap/overlap.py","chain-impact/chain_impact.py","foreign_key_audit.py","group-candidate-support/group.py","distinct-terminal-feasibility/feasibility.py","typed-chain/typed_chain.py","shared-terminal-count-profile/profile.py"]:
    p=root/"portable_lattice/l07"/rel;b=p.read_bytes();marker=b'raise RuntimeError("MUST_NOT_EXECUTE")\n';p.write_bytes(marker+b' '*(len(b)-len(marker)))
    r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(b)
if __name__=='__main__':unittest.main(verbosity=2)
