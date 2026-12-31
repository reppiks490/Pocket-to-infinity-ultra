"""Fixed cross-runtime episode projection oracle over independently enumerated occupancy."""
import datetime as dt,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
E=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
def fixture():return json.loads(Path(globals().get("__file__","test_episode_projection.py")).with_name("producer-receipt.json").read_text(encoding="utf-8"))
def ts(n):return (E+dt.timedelta(seconds=n)).isoformat().replace("+00:00","Z")
def both(q,raw=False):
    src=q.encode() if raw else json.dumps(q,ensure_ascii=False).encode()
    root=Path(globals().get("__file__","test_episode_projection.py")).parent
    cmds=[[sys.executable,"-B",str(root/"episode_projection.py")],["node",str(root/"episode_projection.js")]]
    out=[subprocess.run(c,input=src,capture_output=True,timeout=25) for c in cmds]
    return [(p.returncode,p.stdout) for p in out]
def expect(x,y):return str(F(x,y)) if y else None
def build(states,width=20,minimum=5,tol=F(1),roll=True):
    o=fixture();n=len(states);assert n%width==0
    runs=[];i=0
    while i<n:
        if states[i]!="A":i+=1;continue
        a=i
        while i<n and states[i]=="A":i+=1
        runs.append((a,i))
    Q={t for a,b in runs if b-a>=minimum for t in range(a,b)}
    def stats(a,b):
        z=states[a:b];r={"below_seconds":z.count("B"),"equal_seconds":z.count("E"),"above_seconds":z.count("A"),"left_only_seconds":z.count("L"),"right_only_seconds":z.count("R"),"neither_seconds":z.count("N")}
        r["common_seconds"]=r["below_seconds"]+r["equal_seconds"]+r["above_seconds"]
        r["qualifying_above_seconds"]=sum(t in Q for t in range(a,b));r["nonqualifying_above_seconds"]=r["above_seconds"]-r["qualifying_above_seconds"]
        r["absolute_integral"]=str((tol/2)*r["below_seconds"]+tol*r["equal_seconds"]+(tol+1)*r["above_seconds"]);return r
    def bin(a,b):return dict(stats(a,b),start=ts(a),end=ts(b))
    o.update(minimum_duration_seconds=minimum,target_seconds=width,tolerance_exact=str(tol),episodes=[{"start":ts(a),"end":ts(b),"duration_seconds":b-a,"qualifies":b-a>=minimum} for a,b in runs],bins=[bin(a,a+width) for a in range(0,n,width)])
    o["summary"]=dict(stats(0,n),episode_count=len(runs),qualifying_episode_count=sum(b-a>=minimum for a,b in runs),longest_episode_seconds=max([b-a for a,b in runs],default=0))
    o["rollup"]={"target_seconds":n,"bins":[bin(0,n)]} if roll and n>width else None
    if o["rollup"] is None:o["checks"].pop("rollup_conserved",None)
    return o
class Port(unittest.TestCase):
    def check(self,o):
        p,n=both(o);self.assertEqual(p,n);self.assertEqual(p[0],0,p);r=json.loads(p[1]);s=o["summary"]
        window=sum(s[k] for k in ("common_seconds","left_only_seconds","right_only_seconds","neither_seconds"))
        self.assertEqual(r["common_fraction_of_window_exact"],expect(s["common_seconds"],window));self.assertEqual(r["above_fraction_of_common_exact"],expect(s["above_seconds"],s["common_seconds"]));self.assertEqual(r["qualifying_fraction_of_above_exact"],expect(s["qualifying_above_seconds"],s["above_seconds"]))
        self.assertEqual(r["qualifying_fraction_of_window_exact"],expect(s["qualifying_above_seconds"],window))
        self.assertEqual([x["qualifying_fraction_of_bin_exact"] for x in r["bins"]],[expect(x["qualifying_above_seconds"],o["target_seconds"]) for x in o["bins"]])
        return r
    def refuse(self,q,e,raw=False):
        p,n=both(q,raw);self.assertEqual(p,n);self.assertEqual(p[0],2);self.assertEqual(json.loads(p[1]),{"error":e})
    def test_pinned_fixture(self):
        r=self.check(fixture());self.assertEqual(r["above_fraction_of_common_exact"],"23/26");self.assertEqual(r["qualifying_fraction_of_above_exact"],"18/23")
    def test_independent_occupancy(self):
        rng=random.Random(1813)
        for _ in range(22):self.check(build([rng.choice("ABE LRN".replace(" ","")) for _ in range(60)],minimum=rng.randrange(1,5),tol=F(rng.randrange(1,5),2)))
    def test_zero_and_boundary(self):
        self.check(build(["N"]*60));self.check(build(["E"]*60,tol=F(0)));self.check(build(["A"]*60,tol=F(0),minimum=60))
        self.check(build(["N"]*512,width=1,roll=False));self.refuse(build(["N"]*513,width=1,roll=False),"bin_limit")
    def test_tampered_clipping_and_scope(self):
        o=fixture();o["episodes"][0]["qualifies"]=False;self.refuse(o,"episode_qualification")
        o=fixture();o["episodes"][1]["start"]=o["episodes"][0]["end"];o["episodes"][1]["duration_seconds"]=8;self.refuse(o,"episode_separation")
        o=fixture();o["bins"][0]["qualifying_above_seconds"]=4;o["bins"][0]["nonqualifying_above_seconds"]=1;self.refuse(o,"episode_clipping_mismatch")
        o=fixture();o["rollup"]["bins"][0]["absolute_integral"]="78";self.refuse(o,"rollup_mismatch")
        o=fixture();o["summary"]["episode_count"]=1;self.refuse(o,"summary_mismatch")
        o=fixture();o["tolerance_exact"]="2/2";self.refuse(o,"rational_noncanonical")
        o=fixture();o["unit"]="µ";self.refuse(o,"unit_invalid")
        o=fixture();o["scope"]="fabricated claim";self.refuse(o,"scope_invalid")
        self.refuse('{"x":1,"x":2}',"duplicate_json_key",True)
if __name__=="__main__":unittest.main()
