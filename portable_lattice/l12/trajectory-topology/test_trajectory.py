"""Independent Cartesian/grouping run oracle and fixed actual C/B CLI."""
import collections,copy,hashlib,itertools,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[3]
D="portable_lattice/l12/trajectory-topology/trajectory_topology.py"
C="portable_lattice/l12/cross-horizon-joint/cross_horizon.py"
B="portable_lattice/l12/coupled-retention/coupled_retention.py"
FIELDS=("observed_cells","eligible_missing_cells","ineligible_cells","observed_runs","eligible_missing_runs","longest_observed_run","longest_eligible_missing_run","return_events")
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def call(q,path=D,root=ROOT,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(root/path)],input=enc(q) if raw is None else raw,capture_output=True,timeout=90)
def target(w,mode="repeat",measure="observed_count",op="==",value="1"):
    return dict(wave=w,mode=mode,measure=measure,op=op,value=value)
def joint(vectors,targets=None,groups=None,waves=None,later=None):
    length=len(vectors[0]) if vectors else len(waves or ["w1","w2"])
    waves=waves or [f"w{i+1}" for i in range(length)];ids=[f"PRIVATE_ID_{i}" for i in range(len(vectors))]
    records=[]
    for i,v in enumerate(vectors):
        for j,s in enumerate(v):
            if s!="U":records.append(dict(id=ids[i],wave=waves[j],eligible=s!="I",observed=s=="O"))
    equality=[dict(group_id=f"G{i}",cells=[dict(id=ids[a],wave=waves[b]) for a,b in group]) for i,group in enumerate(groups or [])]
    return dict(coupled_request=dict(panel=dict(baseline_roster=ids,later_waves=later or waves,selected_waves=waves,records=records),equality_groups=equality),
                targets=targets or [target(waves[0]),target(waves[-1],"continuous","observed_count","==","0")])
def envelope(q,h):
    p=call(q,C);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return dict(joint_request=q,joint_stdout_sha256=sha(p.stdout),horizon_wave=h),json.loads(p.stdout)
def signature(rows,h):
    totals=collections.Counter();first=[0]*h;maxo=maxm=0;noreturn=0
    for row in rows:
        prefix=row[:h]
        totals.update(prefix)
        groups=[];offset=0
        for state,items in itertools.groupby(prefix):
            length=len(list(items));groups.append((state,length,offset));offset+=length
        ors=[x[1] for x in groups if x[0]=="O"];mrs=[x[1] for x in groups if x[0]=="M"]
        totals["oruns"]+=len(ors);totals["mruns"]+=len(mrs)
        maxo=max(maxo,max(ors,default=0));maxm=max(maxm,max(mrs,default=0))
        events=[groups[j+2][2] for j in range(len(groups)-2) if [g[0] for g in groups[j:j+3]]==["O","M","O"]]
        totals["returns"]+=len(events)
        if events:first[events[0]]+=1
        else:noreturn+=1
    return (totals["O"],totals["M"],totals["I"],totals["oruns"],totals["mruns"],maxo,maxm,totals["returns"],tuple(first),noreturn)
def target_truth(rows,waves,t):
    h=waves.index(t["wave"]);mode=t["mode"];idx=[h] if mode=="repeat" else range(h+1)
    eligible_sets=[{i for i,row in enumerate(rows) if row[j]!="I"} for j in idx]
    obs_sets=[{i for i,row in enumerate(rows) if row[j]=="O"} for j in idx]
    if mode=="continuous":n=len(set.intersection(*obs_sets));d=len(set.intersection(*eligible_sets))
    else:n=len(set.union(*obs_sets));d=len(set.union(*eligible_sets))
    measure=t["measure"]
    x=Fraction(n) if measure=="observed_count" else Fraction(d) if measure=="eligible_count" else Fraction(n,d) if d else None
    if x is None:return None
    y=Fraction(t["value"]);return {"<":x<y,"<=":x<=y,"==":x==y,">=":x>=y,">":x>y}[t["op"]]
def oracle(q,h):
    p=q["coupled_request"]["panel"];ids=p["baseline_roster"];waves=p["selected_waves"];h=waves.index(h)+1
    known={(r["id"],r["wave"]):"O" if r["observed"] else "M" if r["eligible"] else "I" for r in p["records"]}
    base=[list(known.get((i,w),"U") for w in waves) for i in ids]
    unknown=[(i,j) for i,r in enumerate(base) for j,s in enumerate(r) if s=="U"]
    groups=[[(ids.index(c["id"]),waves.index(c["wave"])) for c in g["cells"]] for g in q["coupled_request"]["equality_groups"]]
    out=collections.defaultdict(lambda:[0,0,0,0,0])
    for combo in itertools.product("OMI",repeat=len(unknown)):
        rows=[r.copy() for r in base]
        for (i,j),s in zip(unknown,combo):rows[i][j]=s
        key=signature(rows,h);v=out[key];v[0]+=1
        if any(len({rows[i][j]=="I" for i,j in group})>1 for group in groups):continue
        v[1]+=1;truth=[target_truth(rows,waves,t) for t in q["targets"]]
        if None in truth:v[4]+=1
        elif all(truth):v[2]+=1
        else:v[3]+=1
    return {k:tuple(v) for k,v in out.items()}
def projection(r):
    return {tuple(x[k] for k in FIELDS)+(tuple(x["first_return_wave_counts"]),x["no_qualifying_return_trajectories"]):tuple(x[k] for k in ("independent_completions","coupled_completions","joint_satisfying_completions","all_defined_nonsatisfying_completions","undefined_completions")) for x in r["topology_distribution"]}
class TrajectoryTests(unittest.TestCase):
    def run_case(self,q,h):
        e,c=envelope(q,h);p=call(e);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
        self.assertEqual(r["joint_stdout_sha256"],e["joint_stdout_sha256"])
        self.assertEqual(projection(r),oracle(q,h))
        for k in ("independent_completion_count","coupled_completion_count","joint_satisfying_completion_count","all_defined_nonsatisfying_completion_count","undefined_completion_count"):
            self.assertEqual(r["completion_counts"][k],c[k])
        self.assertNotIn("PRIVATE_ID",json.dumps(r));self.assertNotIn("known_states",json.dumps(r));self.assertNotIn("hypothetical_assignment",json.dumps(r))
        return r,e,c
    def test_same_c_vector_different_runs_and_returns(self):
        q=joint(["UUUUU"],targets=[target("w5"),target("w5","continuous","observed_count","==","0")],groups=[[(0,i) for i in range(5)]])
        r,e,c=self.run_case(q,"w5")
        a=signature(["OOMMO"],5);b=signature(["OMOMO"],5)
        self.assertEqual(a[:3],b[:3]);self.assertNotEqual(a,b)
        self.assertEqual(a[5],2);self.assertEqual(b[5],1);self.assertEqual(a[7],1);self.assertEqual(b[7],2)
        for key in (a,b):self.assertGreater(projection(r)[key][2],0)
    def test_ineligible_break_and_leading_missing_not_return(self):
        q=joint(["MOMIO","OIMMO","OMOMO"],targets=[target("w5","repeat","observed_count","==","3"),target("w5","continuous","observed_count","==","0")])
        r,e,c=self.run_case(q,"w5")
        x=r["topology_distribution"][0]
        self.assertEqual(x["return_events"],2)
        self.assertEqual(x["first_return_wave_counts"],[0,0,1,0,0])
        self.assertEqual(x["no_qualifying_return_trajectories"],2)
    def test_future_targets_and_selected_gap_prefix(self):
        waves=["w1","w3","w5"];q=joint(["OMU"],targets=[target("w5"),target("w3","continuous","observed_count","==","0")],waves=waves,later=["w1","w2","w3","w4","w5"])
        q["coupled_request"]["panel"]["records"].append(dict(id="PRIVATE_ID_0",wave="w2",eligible=False,observed=False))
        r,e,c=self.run_case(q,"w3")
        self.assertEqual(r["selected_prefix"],["w1","w3"]);self.assertEqual(len(r["topology_distribution"]),1)
        self.assertEqual(r["topology_distribution"][0]["joint_satisfying_completions"],1)
    def test_undefined_and_empty_roster_separate(self):
        q=joint(["UU"],targets=[target("w1","repeat","eligible_ratio","==","1"),target("w2","continuous","observed_count","==","0")])
        r,e,c=self.run_case(q,"w2")
        self.assertGreater(r["completion_counts"]["undefined_completion_count"],0)
        q=joint([],targets=[target("w1","repeat","eligible_ratio","==","0"),target("w2","continuous","observed_count","==","0")])
        r,e,c=self.run_case(q,"w2");x=r["topology_distribution"][0]
        self.assertEqual(x["undefined_completions"],1);self.assertEqual(x["observed_cells"],0);self.assertEqual(x["no_qualifying_return_trajectories"],0)
    def test_seeded_tiny_direct_model_oracle(self):
        rng=random.Random(825610)
        for _ in range(32):
            h=rng.randrange(2,5);vectors=["".join(rng.choice("OMIU") for j in range(h)) for i in range(rng.randrange(1,4))]
            unknown=[(i,j) for i,row in enumerate(vectors) for j,s in enumerate(row) if s=="U"]
            if len(unknown)>8:continue
            groups=[rng.sample(unknown,rng.randrange(2,len(unknown)+1))] if len(unknown)>1 and rng.randrange(2) else []
            w=[f"w{i+1}" for i in range(h)]
            q=joint(vectors,targets=[target(w[0],"repeat",rng.choice(["eligible_ratio","observed_count","eligible_count"]),">=","1"),target(w[-1],"continuous","observed_count","==","0")],groups=groups)
            self.run_case(q,rng.choice(w))
    def test_actual_b_c_receipts_and_refusal(self):
        q=joint(["UO","MU"],targets=[target("w1","repeat","eligible_ratio",">=","0"),target("w2","continuous","observed_count","==","0")],groups=[[(0,0),(1,1)]])
        r,e,c=self.run_case(q,"w2")
        b=call(q["coupled_request"],B);self.assertEqual(b.returncode,0);self.assertEqual(r["coupled_retention_stdout_sha256"],sha(b.stdout))
        for x in [dict(e,joint_stdout_sha256="0"*64),dict(e,horizon_wave="bad"),dict(e,horizon_wave=None),dict(e,extra=1)]:
            p=call(x);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        bad=copy.deepcopy(q);bad["coupled_request"]["equality_groups"][0]["cells"][0]["wave"]="w2"
        p=call(dict(e,joint_request=bad));self.assertEqual(p.returncode,2)
        for raw in [b'{"horizon_wave":"x","horizon_wave":"y"}',b'\xff',b'{"x":1}',b'{"x":1.0}',b'{"x":NaN}',b' '*(768*1024+1)]:
            p=call(None,raw=raw);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        wire=enc(e);self.assertEqual(call(None,raw=wire+b" "*(768*1024-len(wire))).returncode,0)
    def test_eight_unknown_bound_and_eligibility_coupling(self):
        q=joint(["UUUUUUUU"],targets=[target("w8"),target("w8","continuous","observed_count","==","0")])
        r,e,c=self.run_case(q,"w8");self.assertEqual(r["completion_counts"]["independent_completion_count"],6561)
        q["coupled_request"]["equality_groups"]=[dict(group_id="all",cells=[dict(id="PRIVATE_ID_0",wave=f"w{i+1}") for i in range(8)])]
        r,e,c=self.run_case(q,"w8");self.assertEqual(r["completion_counts"]["coupled_completion_count"],257)
        bad=joint(["UUUUU","UUUUU"]);self.assertEqual(call(dict(e,joint_request=bad)).returncode,2)
    def test_pin_missing_and_same_length_marker(self):
        e,c=envelope(joint(["UU"]),"w2")
        paths=[D,C,B,"portable_lattice/l12/roster-retention-bounds/retention_bounds.py","portable_lattice/l12/attrition.py"]
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            for f in paths:
                p=root/f;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,p)
            self.assertEqual(call(e,root=root).returncode,0)
            for f in paths[1:]:
                p=root/f;data=p.read_bytes();marker=b'print("UNEXPECTED_MARKER")\n';p.write_bytes(marker+data[len(marker):])
                x=call(e,root=root);self.assertEqual(x.returncode,2);self.assertEqual(x.stdout,b"");self.assertNotIn(b"UNEXPECTED_MARKER",x.stderr)
                p.unlink();self.assertEqual(call(e,root=root).returncode,2);p.write_bytes(data)
if __name__=="__main__":unittest.main()
