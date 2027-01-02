import collections,copy,hashlib,itertools,json,random,subprocess,sys,unittest,tempfile,shutil
from fractions import Fraction
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;CLI=P/"factorial.py"
G=L/"conditional-rate-support/conditional_support.py";F=L/"eligibility-count-profile/profile.py";C=L/"multi-metric-joint/multi_metric.py";B=L/"joint-feasibility/joint_feasibility.py"
def cj(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(x):return hashlib.sha256(x).hexdigest()
def run(p,q):return subprocess.run([sys.executable,"-I","-B",str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def get(p,q):
    z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def row(i,e,inv=True,r="none"):return dict(id=i,eligibility=e,invited=inv,response_status=r)
def model():
    rows=[row("fixed_complete","eligible",True,"complete"),row("fixed_none","eligible"),row("unknown_partial","unknown",True,"partial")]
    return dict(roster_ids=[r["id"] for r in rows],shared_unknown_ids=["unknown_partial"],waves=[dict(wave_id="before",records=rows),dict(wave_id="after",records=copy.deepcopy(rows))])
def metrics(threshold):
    return [dict(metric="eligible_complete",constraints=[dict(target="before_rate",op="==",value=threshold)]),dict(metric="eligible_nonexcluded_recorded_response",constraints=[dict(target="after_rate",op=">=",value="0")])]
ZERO=((0,0),(0,0),(0,0));ONE=((1,1),(0,0),(0,0));ALL=((0,12),(0,12),(0,12))
def bind(s,metric_sets,windows):
    cols=[]
    for m in metric_sets:
        c=dict(coupled_request=copy.deepcopy(s),metrics=copy.deepcopy(m))
        for v in c["metrics"]:
            v["receipt_sha256"]=sha(get(B,dict(coupled_request=s,metric=v["metric"],constraints=v["constraints"])))
        f=dict(joint_request=c,joint_stdout_sha256=sha(get(C,c)))
        cols.append((f,sha(get(F,f))))
    grid=[]
    for w in windows:
        for f,p in cols:
            g=dict(profile_request=f,profile_stdout_sha256=p,eligibility_count_intervals=[dict(minimum=a,maximum=b) for a,b in w])
            grid.append(dict(request=g,stdout_sha256=sha(get(G,g))))
    return dict(cells=grid)
def oracle(q):
    import operator
    op={"<":operator.lt,"<=":operator.le,"==":operator.eq,">=":operator.ge,">":operator.gt}
    model=q["cells"][0]["request"]["profile_request"]["joint_request"]["coupled_request"];sh=set(model["shared_unknown_ids"]);ww=[w["records"] for w in model["waves"]]
    choices=[]
    for w in ww:
        ids=[r["id"] for r in w if r["eligibility"]=="unknown"]
        choices.append([set(t) for n in range(len(ids)+1) for t in itertools.combinations(ids,n)])
    tally=collections.Counter()
    for a,b in itertools.product(*choices):
        if (a&sh)!=(b&sh):continue
        k=(len(a&sh),len(a-sh),len(b-sh));states=[]
        for cell in q["cells"]:
            req=cell["request"];m=req["profile_request"]["joint_request"]["metrics"]
            if not all(z["minimum"]<=n<=z["maximum"] for z,n in zip(req["eligibility_count_intervals"],k)):
                states.append("outside");continue
            outcomes=[]
            for metric in m:
                pair=[]
                for rows,selection in zip(ww,(a,b)):
                    group=[r for r in rows if (r["eligibility"]=="eligible" or r["id"] in selection) and (not metric["metric"].startswith("invited_") or r["invited"])]
                    num=sum(r["invited"] and (r["response_status"]=="complete" or ("nonexcluded" in metric["metric"] and r["response_status"]=="partial")) for r in group)
                    pair.append(Fraction(num,len(group)) if group else None)
                if None in pair:outcomes.append(None)
                else:
                    d=dict(before_rate=pair[0],after_rate=pair[1],change=pair[1]-pair[0])
                    outcomes.append(all(op[t["op"]](d[t["target"]],Fraction(t["value"])) for t in metric["constraints"]))
            states.append("undefined" if None in outcomes else "pass" if all(outcomes) else "fail")
        tally[tuple(states)]+=1
    return tally
def check(q):
    r=json.loads(get(CLI,q));actual={tuple(x["states"]):x["count"] for x in r["patterns"]}
    assert actual==oracle(q),(actual,oracle(q))
    return r
class Tests(unittest.TestCase):
    def test_equal_endpoints_opposite_effects(self):
        r=check(bind(model(),[metrics("1/2"),metrics("1/3")],[ZERO,ONE]))
        self.assertEqual(r["pass_counts"],[1,0,0,1]);self.assertEqual(r["pass_count_contrast"],2)
        self.assertEqual(r["threshold_effects"],[-1,1])
        self.assertEqual(r["window_effects"],[-1,1])
        self.assertEqual(r["window_assignment_overlap"],{"common":0,"window0_only":1,"window1_only":1,"neither":0})
    def test_overlap_shared_turnover(self):
        r=check(bind(model(),[metrics("1/2"),metrics("1/3")],[ALL,ONE]))
        self.assertEqual(r["pass_counts"],[1,1,0,1])
        self.assertEqual(r["window_assignment_overlap"]["common"],1)
        self.assertEqual(r["threshold_turnover"][0],{"pass_gain":1,"pass_loss":1,"both_pass":0,"both_fail":0,"undefined":0})
    def test_empty_vs_undefined(self):
        s=model();s["roster_ids"]=["x"];s["shared_unknown_ids"]=[]
        for w in s["waves"]:w["records"]=[row("x","eligible",False)]
        m0=metrics("1/2");m1=metrics("1/3")
        for a in (m0,m1):a[0]["metric"]="invited_eligible_complete"
        r=check(bind(s,[m0,m1],[ZERO,ONE]))
        self.assertEqual([x["status"] for x in r["cells"]],["joint_undefined_only","joint_undefined_only","empty_condition","empty_condition"])
        self.assertEqual(r["patterns"],[{"states":["undefined","undefined","outside","outside"],"count":1}])
    def test_incompatible_and_pin_refusals(self):
        q=bind(model(),[metrics("1/2"),metrics("1/3")],[ZERO,ONE])
        for change in ("stale","crosswindow","crosscolumn","model","samewindow","samethreshold"):
            z=copy.deepcopy(q)
            if change=="stale":z["cells"][2]["stdout_sha256"]="0"*64
            elif change=="crosswindow":z["cells"][0],z["cells"][2]=z["cells"][2],z["cells"][0]
            elif change=="crosscolumn":z["cells"][0],z["cells"][1]=z["cells"][1],z["cells"][0]
            elif change=="model":z["cells"][0]["request"]["profile_request"]["joint_request"]["coupled_request"]["shared_unknown_ids"]=[]
            elif change=="samewindow":z["cells"][2:]=copy.deepcopy(z["cells"][:2])
            else:z["cells"][1]=copy.deepcopy(z["cells"][0]);z["cells"][3]=copy.deepcopy(z["cells"][2])
            x=run(CLI,z);self.assertEqual((x.returncode,x.stdout),(2,b""),change)
    def test_seeded_direct_oracle(self):
        rng=random.Random(1001)
        for i in range(3):
            s=model()
            if i%2:s["shared_unknown_ids"]=[]
            for w in s["waves"]:
                r=w["records"][-1];r["invited"]=bool(rng.randrange(2));r["response_status"]=rng.choice(["none","partial","complete"]) if r["invited"] else "none"
            check(bind(s,[metrics("1/2"),metrics("1/3")],[ALL,ZERO]))
    def test_wire_and_privacy(self):
        q=bind(model(),[metrics("1/2"),metrics("1/3")],[ZERO,ONE])
        out=get(CLI,q)
        for term in (b"fixed_complete",b"unknown_partial",b"1/2",b"1/3"):
            self.assertNotIn(term,out)
        for raw in (b'{"cells":[],"cells":[]}',b'{"cells":1.0}',b'\xff',b' '*4203521):
            x=run(CLI,raw);self.assertEqual((x.returncode,x.stdout),(2,b""))
    def test_exact_4096_boundary(self):
        s=model();s["roster_ids"]=[f"x{i}" for i in range(12)];s["shared_unknown_ids"]=s["roster_ids"]
        for w in s["waves"]:w["records"]=[row(i,"unknown",True,"complete") for i in s["roster_ids"]]
        r=json.loads(get(CLI,bind(s,[metrics("1/2"),metrics("1/3")],[ALL,ONE])))
        self.assertEqual(r["full_assignment_count"],4096);self.assertEqual(sum(x["count"] for x in r["patterns"]),4096)
        self.assertEqual({tuple(x["states"]):x["count"] for x in r["patterns"]},{("undefined","undefined","outside","outside"):1,("fail","fail","fail","fail"):12,("fail","fail","outside","outside"):4083})
    def test_dependency_guard(self):
        q=bind(model(),[metrics("1/2"),metrics("1/3")],[ZERO,ONE])
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)/"portable_lattice/l10";dst.mkdir(parents=True)
            for rel in ("conditional-rate-support/conditional_support.py","eligibility-count-profile/profile.py","one-bit-sensitivity/sensitivity.py","bounds/eligibility_bounds.py","coupled-wave-bounds/coupled_bounds.py","joint-feasibility/joint_feasibility.py","multi-metric-joint/multi_metric.py","survey_flow.py","conditional-threshold-factorial/factorial.py"):
                f=dst/rel;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy(L/rel,f)
            with (dst/"conditional-rate-support/conditional_support.py").open("ab") as f:f.write(b"\nprint('UNREVIEWED_MARKER')\n")
            x=run(dst/"conditional-threshold-factorial/factorial.py",q)
            self.assertEqual((x.returncode,x.stdout),(2,b""));self.assertNotIn(b"UNREVIEWED_MARKER",x.stderr)
if __name__=="__main__":unittest.main()

