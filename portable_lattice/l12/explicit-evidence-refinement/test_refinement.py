import copy,hashlib,itertools,json,operator,subprocess,sys,tempfile,unittest,random,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;CLI=P/"evidence_refinement.py";K=L/"triple-common-support-gate/triple_gate.py";J=L/"three-wave-common-support/three_common.py";C=L/"cross-horizon-joint/cross_horizon.py"
def cj(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,"-I","-B",str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def get(p,q):
    z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def make(tr,groups=(),targets=None,indices=(0,1,2),floor=1,ranges=(("1","1"),("1","1")),minrate="1"):
    n=len(tr[0]) if tr else 3;waves=[f"w{i}" for i in range(n)];ids=[f"synthetic-private-{i}" for i in range(len(tr))]
    records=[dict(id=i,wave=w,eligible=t!="I",observed=t=="O") for i,v in zip(ids,tr) for w,t in zip(waves,v) if t!="U"]
    eq=[dict(group_id=f"g{j}",cells=[dict(id=ids[i],wave=waves[k]) for i,k in cells]) for j,cells in enumerate(groups)]
    q=dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=waves,selected_waves=waves,records=records),equality_groups=eq),targets=targets or [dict(wave=waves[i],mode="repeat",measure="eligible_count",op=">=",value="0") for i in range(3)])
    j=dict(joint_request=q,joint_stdout_sha256=sha(get(C,q)),target_indices=list(indices))
    return dict(three_wave_request=j,three_wave_stdout_sha256=sha(get(J,j)),min_common_denominator=floor,adjacent_difference_ranges=[dict(minimum=a,maximum=b) for a,b in ranges],min_all_three_observed_rate=minrate)
def bind(q):return dict(request=q,stdout_sha256=sha(get(K,q)))
def pair(before,after,**kw):return dict(before=bind(make(before,**kw)),after=bind(make(after,**kw)))
def example():return pair(["UUU"],["UOU"],ranges=(("1","1"),("-1","1")),minrate="0")
def eliminated():return pair(["UUU"],["UMU"],ranges=(("1","1"),("-1","1")),minrate="0")
class Test(unittest.TestCase):
 def good(self,q):
  r=run(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'synthetic-private',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=run(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_EVIDENCE_REFINEMENT"}\n'))
 def test_equal_size_different_support(self):
  a=self.good(example())['domains']['all_admissible'];b=self.good(eliminated())['domains']['all_admissible']
  self.assertEqual((a['before']['completion_count'],a['retained']['completion_count'],b['retained']['completion_count']),(27,9,9))
  self.assertEqual((a['retained']['joint_passing'],b['retained']['joint_passing']),(2,0));self.assertFalse(a['joint_support_eliminated']);self.assertTrue(b['joint_support_eliminated'])
 def test_zero_and_empty_true(self):
  targets=[dict(wave=f"w{i}",mode="repeat",measure="eligible_count",op=">=",value="0") for i in range(3)]+[dict(wave="w3",mode="repeat",measure="eligible_ratio",op="==",value="1")]
  r=self.good(pair(["UUUU"],["IUUO"],targets=targets,ranges=(("-1","1"),("-1","1")),minrate="0"))
  self.assertEqual(r['domains']['all_admissible']['retained']['classification'],'no_defined_common')
  z=self.good(pair(["UUUU"],["UUUI"],targets=targets,ranges=(("-1","1"),("-1","1")),minrate="0"))
  self.assertEqual(z['domains']['original_conjunction_true']['retained']['classification'],'empty_domain')
 def test_grouped_preserved(self):
  r=self.good(pair(["UUU"],["UUO"],groups=[[(0,0),(0,1)]],ranges=(("-1","1"),("-1","1")),minrate="0"))
  self.assertEqual((r['domains']['all_admissible']['before']['completion_count'],r['domains']['all_admissible']['retained']['completion_count']),(15,5))
 def test_independent_small(self):
  rng=random.Random(1201)
  for _ in range(4):
   after=rng.choice("OMI")+"UU";q=pair(["UUU"],[after],ranges=(("-1","1"),("-1","1")),minrate="0");r=self.good(q)
   want=[]
   for s in itertools.product("OMI",repeat=3):
    if s[0]==after[0]:want.append(s)
   common=sum(all(x!="I" for x in s) for s in want)
   self.assertEqual(r['domains']['all_admissible']['retained']['defined_common'],common)
   self.assertEqual(r['domains']['all_admissible']['removed']['completion_count'],27-len(want))
 def test_maximum(self):
  r=self.good(pair(["UUU","UUU","UUI"],["OUU","UUU","UUI"],ranges=(("-1","1"),("-1","1")),minrate="0"))
  self.assertEqual((r['domains']['all_admissible']['before']['completion_count'],r['domains']['all_admissible']['retained']['completion_count']),(6561,2187))
 def test_changed_contract(self):
  q=example()
  for f in [lambda z:z['after']['request'].update(min_common_denominator=2),lambda z:z['before'].update(stdout_sha256='0'*64),lambda z:z.update(extra=0)]:
   x=copy.deepcopy(q);f(x);self.bad(x)
  self.bad(pair(["OUU"],["MUO"]));self.bad(pair(["UUO"],["UUU"]));self.bad(pair(["UUU"],["UUU"]))
  self.bad(dict(before=bind(make(["UUU"],groups=[[(0,0),(0,1)]])),after=bind(make(["OUU"]))))
 def test_duplicate_record_and_shape(self):
  q=example();p=q['after']['request']['three_wave_request']['joint_request']['coupled_request']['panel'];p['records'].append(copy.deepcopy(p['records'][0]));self.bad(q)
  self.bad(b'{"before":{},"before":{}}')
 def test_dependency_gates(self):
  q=example();deps=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);entry=root/CLI.relative_to(P.parents[2]);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    x=root/d['path'];x.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P.parents[2]/d['path'],x)
   self.assertEqual(run(entry,q).returncode,0)
   for d in deps:
    x=root/d['path'];orig=x.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();x.write_bytes(code+b' '*(len(orig)-len(code)));a=run(entry,q);self.assertEqual((a.returncode,a.stdout,a.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());x.write_bytes(orig)
if __name__=='__main__':unittest.main()
