import copy,hashlib,itertools,json,operator,subprocess,sys,tempfile,unittest,random,shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;CLI=P/"triple_gate.py";J=L/"three-wave-common-support/three_common.py";C=L/"cross-horizon-joint/cross_horizon.py"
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
def oracle(tr,groups,q):
    j=q["three_wave_request"];p=j["joint_request"]["coupled_request"]["panel"];waves=p["selected_waves"];targets=j["joint_request"]["targets"];js=[waves.index(targets[i]["wave"]) for i in j["target_indices"]]
    unknown=[(i,k) for i,r in enumerate(tr) for k,t in enumerate(r) if t=="U"]
    ops={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
    h={name:Counter() for name in ("all_admissible","original_conjunction_true")};classes=Counter()
    for values in itertools.product("OMI",repeat=len(unknown)):
        rows=[list(r) for r in tr]
        for (i,k),v in zip(unknown,values):rows[i][k]=v
        if any(len({rows[i][k]!="I" for i,k in g})!=1 for g in groups):continue
        flags=[]
        for t in targets:
            k=waves.index(t["wave"]);o=e=0
            for row in rows:
                w=row[:k+1];a,b=(w[-1]=="O",w[-1]!="I") if t["mode"]=="repeat" else ("O" in w,any(x!="I" for x in w)) if t["mode"]=="by_horizon" else (all(x=="O" for x in w),all(x!="I" for x in w))
                o+=a;e+=b
            v=Fraction(o) if t["measure"]=="observed_count" else Fraction(e) if t["measure"]=="eligible_count" else Fraction(o,e) if e else None
            flags.append(None if v is None else ops[t["op"]](v,Fraction(t["value"])))
        status=None if None in flags else all(flags);classes["undefined" if status is None else "true" if status else "false"]+=1
        common=[r for r in rows if all(r[k]!="I" for k in js)]
        den=len(common);key=None
        if den:
            observed=[sum(r[k]=="O" for r in common) for k in js];rr=[Fraction(x,den) for x in observed]
            dd=[rr[1]-rr[0],rr[2]-rr[1]];joint=Fraction(sum(all(r[k]=="O" for k in js) for r in common),den)
            choices=[den>=q["min_common_denominator"],*(Fraction(v["minimum"])<=d<=Fraction(v["maximum"]) for d,v in zip(dd,q["adjacent_difference_ranges"])),joint>=Fraction(q["min_all_three_observed_rate"])]
            key=sum(1<<i for i,v in enumerate(choices) if v)
        h["all_admissible"][key]+=1
        if status is True:h["original_conjunction_true"][key]+=1
    return h,{k:classes[k] for k in ("true","false","undefined")}
def check(tr,groups=(),**kw):
    q=make(tr,groups,**kw);r=json.loads(get(CLI,q));h,classes=oracle(tr,groups,q)
    assert r["original_conjunction_counts"]==classes
    for name,tally in h.items():
        got=r["domains"][name];assert got["completion_count"]==sum(tally.values()) and got["undefined_common"]==tally[None]
        assert {x["mask"]:x["completion_count"] for x in got["condition_mask_counts"]}=={k:v for k,v in tally.items() if k is not None}
        assert got["joint_passing"]==tally[15]
    return r
class Tests(unittest.TestCase):
    def test_joint_impossible_individual_possible(self):
        r=check(["UUU"])
        for v in r["domains"].values():
            self.assertEqual((v["completion_count"],v["undefined_common"],v["defined_common"],v["joint_passing"]),(27,19,8,0))
            self.assertEqual(v["marginal_passing"],[8,2,2,1]);self.assertTrue(v["individually_attainable_joint_impossible"])
    def test_relaxed_supported(self):
        r=check(["UUU"],ranges=(("1","1"),("-1","1")),minrate="0")
        self.assertEqual(r["domains"]["original_conjunction_true"]["joint_passing"],2)
    def test_fourth_constraint_separates_domains(self):
        targets=[dict(wave=f"w{i}",mode="repeat",measure="eligible_count",op=">=",value="0") for i in range(3)]+[dict(wave="w3",mode="repeat",measure="eligible_ratio",op="==",value="1")]
        r=check(["UUUU"],targets=targets,ranges=(("-1","1"),("-1","1")),minrate="0")
        self.assertEqual(r["original_conjunction_counts"],dict(true=27,false=27,undefined=27))
        self.assertEqual(r["domains"]["all_admissible"]["joint_passing"],24);self.assertEqual(r["domains"]["original_conjunction_true"]["joint_passing"],8)
    def test_zero_vs_low_positive_vs_empty_true(self):
        zero=check(["IOO"],ranges=(("-1","1"),("-1","1")),minrate="0")
        self.assertEqual(zero["domains"]["all_admissible"]["classification"],"no_defined_common")
        low=check(["OOO"],floor=2,ranges=(("-1","1"),("-1","1")),minrate="0")
        self.assertEqual(low["domains"]["all_admissible"]["below_minimum_common"],1)
        targets=[dict(wave=f"w{i}",mode="repeat",measure="observed_count" if i==0 else "eligible_count",op="==",value="0" if i==0 else "1") for i in range(3)]
        empty=check(["OOO"],targets=targets,ranges=(("-1","1"),("-1","1")),minrate="0")
        self.assertEqual(empty["domains"]["original_conjunction_true"]["classification"],"empty_domain")
    def test_seeded_ternary_and_equalities(self):
        rng=random.Random(1207)
        for i in range(5):
            tr=["UU"+rng.choice("OMI"),rng.choice("OMI")+rng.choice("OMI")+"U"]
            groups=[[(0,0),(0,1)]] if i%2 else []
            check(tr,groups,ranges=(("-1/2","1"),("-1","1/2")),minrate="1/2")
    def test_6561_boundary(self):
        r=check(["UUU","UUU","UUI"],ranges=(("-1","1"),("-1","1")),minrate="0")
        self.assertEqual(r["domains"]["all_admissible"]["completion_count"],6561)
    def test_invalid_and_no_raw_values(self):
        q=make(["UUU"]);r=get(CLI,q);self.assertNotIn(b"synthetic-private",r);self.assertNotIn(b"profiles",r)
        for field,value in [("min_common_denominator",0),("min_common_denominator",True),("min_all_three_observed_rate","1.0"),("min_all_three_observed_rate","2"),("three_wave_stdout_sha256","0"*64),("adjacent_difference_ranges",[dict(minimum="1",maximum="0")]*2)]:
            z=copy.deepcopy(q);z[field]=value;x=run(CLI,z);self.assertEqual((x.returncode,x.stdout),(2,b""),field)
        for raw in (b'{"three_wave_request":{},"three_wave_request":{}}',b'\xff',b' '*528385):
            x=run(CLI,raw);self.assertEqual((x.returncode,x.stdout),(2,b""))
    def test_dependency_guard(self):
        q=make(["UUU"])
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)/"portable_lattice/l12";dst.mkdir(parents=True)
            for rel in ("three-wave-common-support/three_common.py","common-eligible-denominators/common_eligible.py","attrition.py","roster-retention-bounds/retention_bounds.py","coupled-retention/coupled_retention.py","cross-horizon-joint/cross_horizon.py","triple-common-support-gate/triple_gate.py"):
                f=dst/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy(L/rel,f)
            p=dst/"three-wave-common-support/three_common.py";p.write_bytes(p.read_bytes()+b"\nprint('UNREVIEWED_MARKER')\n")
            x=run(dst/"triple-common-support-gate/triple_gate.py",q);self.assertEqual((x.returncode,x.stdout),(2,b""));self.assertNotIn(b"UNREVIEWED_MARKER",x.stderr)
if __name__=="__main__":unittest.main()

