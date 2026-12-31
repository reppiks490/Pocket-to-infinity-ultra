import csv,io,json,unittest,subprocess,sys,random,datetime as dt,hashlib
from pathlib import Path
CLI=Path(__file__).with_name("hierarchy.py")
def ts(t):return dt.datetime.fromtimestamp(t,dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def row(t):return (t,100+t%7,120+t%9,90+t%5,102+t%7+(t%2),(t%4)+1)
def oracle(rows):return (rows[0][0],rows[0][1],max(r[2] for r in rows),min(r[3] for r in rows),rows[-1][4],sum(r[5] for r in rows))
def chart(id,rows,step,window=(0,300),context="FICT-A",kind="time",unit="seconds",count=True,extra=()):
    out=io.StringIO(newline="");w=csv.writer(out,lineterminator="\n")
    w.writerow(["time","open","high","low","close"]+(["observation_count"] if count else [])+list(extra))
    for t,o,h,l,c,n in rows:w.writerow([t if unit=="seconds" else t*1000 if unit=="milliseconds" else ts(t),o,h,l,c]+([n] if count else [])+[""]*len(extra))
    return {"id":id,"context":context,"kind":kind,"timestamp_unit":unit,"interval_seconds":step,"window_start":ts(window[0]),"window_end":ts(window[1]),"csv":out.getvalue()}
def fixture(rows=None):
    if rows is None:rows=[row(t) for t in range(300)]
    start=rows[0][0];window=(start,start+300)
    mid=[oracle(rows[i:i+30]) for i in range(0,300,30)]
    return {"schema":"AQ02-V3-hierarchy-1","exports":[chart("fine",rows,1,window,extra=("Delta",)),chart("middle",mid,30,window,unit="milliseconds"),chart("top",[oracle(rows)],300,window,unit="iso")]}
def run(obj,code=0):
    p=subprocess.run([sys.executable,"-B",str(CLI)],input=json.dumps(obj).encode(),capture_output=True)
    if p.returncode!=code:raise AssertionError((p.returncode,p.stdout[:1000],p.stderr))
    return json.loads(p.stdout)
class TestHierarchy(unittest.TestCase):
    def test_full_hierarchy(self):
        got=run(fixture());top=got["top"][0]
        self.assertEqual(top["status"],"corroborated")
        self.assertTrue(top["finest_supported"]);self.assertEqual(top["fine_usable"],300)
        self.assertEqual(top["effective"],[str(x) for x in oracle([row(i) for i in range(300)])[1:5]]+[750])
        self.assertEqual(top["child_statuses"],{"corroborated":10})
        self.assertEqual(got["exports"][0]["structure"]["columns"]["footprint"]["delta"],{"blank":300,"nonblank":0})
        self.assertFalse(got["exports"][1]["structure"]["columns"]["footprint_columns_present"])
    def test_direct_only_middle_is_not_finest(self):
        req=fixture();req["exports"][0]=chart("fine",[row(i) for i in range(300) if not 60<=i<90],1)
        got=run(req);top=got["top"][0]
        self.assertEqual(top["status"],"corroborated");self.assertFalse(top["finest_supported"])
        self.assertEqual(top["fine_usable"],270);self.assertEqual(top["child_statuses"]["direct_only"],1)
        mid=got["middle"][2];self.assertEqual(mid["status"],"direct_only");self.assertEqual(mid["fine_usable"],0)
        self.assertEqual(mid["first_missing_child"],ts(60))
    def test_missing_middle_and_fine_is_not_invented(self):
        req=fixture();req["exports"][0]=chart("fine",[row(i) for i in range(300) if not 60<=i<90],1)
        mids=[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30) if i!=60]
        req["exports"][1]=chart("middle",mids,30)
        got=run(req);top=got["top"][0]
        self.assertEqual(top["status"],"direct_only");self.assertIsNone(top["computed"]);self.assertFalse(top["finest_supported"])
        self.assertEqual(top["first_missing_child"],ts(60))
        self.assertEqual(got["middle"][2]["status"],"incomplete")
    def test_conflict_middle_propagates_despite_direct_top(self):
        req=fixture();mids=[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30)]
        mids[2]=(*mids[2][:2],mids[2][2]+1,*mids[2][3:])
        req["exports"][1]=chart("middle",mids,30)
        got=run(req);self.assertEqual(got["middle"][2]["status"],"blocked_conflict")
        top=got["top"][0];self.assertEqual(top["status"],"blocked_conflict");self.assertIsNone(top["effective"])
        self.assertEqual(top["first_conflict"]["timestamp"],ts(60));self.assertEqual(top["first_conflict"]["interval_seconds"],30)
        self.assertEqual(top["first_conflict"]["reason"],"direct_aggregate_mismatch")
    def test_leaf_conflict_propagates(self):
        req=fixture();r=row(31);req["exports"].append(chart("other",[(r[0],r[1],r[2]+1,*r[3:])],1))
        got=run(req);top=got["top"][0];self.assertEqual(top["status"],"blocked_conflict")
        self.assertEqual(top["first_conflict"],{"timestamp":ts(31),"interval_seconds":1,"reason":"direct_disagreement"})
        self.assertEqual(got["direct_conflicts"][0]["witnesses"][0]["export_id"],"fine")
    def test_derived_only_and_no_direct_top(self):
        req=fixture();req["exports"]=req["exports"][:1]
        got=run(req);self.assertEqual(got["top"][0]["status"],"derived_only")
        self.assertTrue(got["top"][0]["finest_supported"]);self.assertEqual(got["top"][0]["child_statuses"],{"derived_only":10})
    def test_context_and_transformed_quarantine(self):
        req=fixture();req["exports"][1]["context"]="OTHER"
        req["exports"].append(chart("ha",[row(i) for i in range(300)],None,kind="heikin_ashi"))
        got=run(req);self.assertEqual(got["exports"][-1]["disposition"],"quarantined_declared_non_time")
        by={x["context"]:x for x in got["top"]};self.assertTrue(by["FICT-A"]["finest_supported"]);self.assertFalse(by["OTHER"]["finest_supported"])
        self.assertEqual(by["OTHER"]["fine_usable"],0)
    def test_unknown_count_not_invented(self):
        req=fixture();req["exports"][1]=chart("middle",[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30)],30,count=False)
        got=run(req);self.assertTrue(got["top"][0]["finest_supported"]);self.assertIsNone(got["top"][0]["effective"][-1])
        self.assertEqual(got["middle"][0]["count_status"],"unknown")
    def test_independent_coarse_oracles_and_custody(self):
        rng=random.Random(514)
        for start in (-300,0,600):
            rows=[]
            for t in range(start,start+300):
                a,b=rng.randrange(-100,100),rng.randrange(-100,100)
                rows.append((t,a,max(a,b)+2,min(a,b)-3,b,rng.randrange(0,20)))
            req=fixture(rows);got=run(req)
            self.assertEqual(got["top"][0]["effective"],[str(x) for x in oracle(rows)[1:5]]+[sum(r[5] for r in rows)])
            for spec,e in zip(req["exports"],got["exports"]):
                self.assertEqual(e["custody"]["hashed_sha256"],hashlib.sha256(spec["csv"].encode()).hexdigest())
    def test_refusals(self):
        req=fixture();req["exports"][1]["interval_seconds"]=60;self.assertEqual(run(req,2)["error"],"interval_seconds")
        req=fixture();req["exports"][1]["window_start"]=ts(1);self.assertEqual(run(req,2)["error"],"window_alignment")
        req=fixture();req["exports"][0]["id"]="middle";self.assertEqual(run(req,2)["error"],"duplicate_export_id")
        req=fixture();req["exports"][2]["window_end"]=ts(300*129);self.assertEqual(run(req,2)["error"],"parent_limit")
    def test_partial_middle_bound_contradiction(self):
        req=fixture()
        req["exports"][0]=chart("fine",[row(i) for i in range(300) if i!=65],1)
        mids=[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30)]
        m=mids[2];mids[2]=(m[0],m[1],m[2]-1,m[3],m[4],m[5])
        req["exports"][1]=chart("middle",mids,30)
        got=run(req);mid=got["middle"][2]
        self.assertEqual(mid["status"],"blocked_conflict")
        self.assertEqual(mid["first_conflict"]["reason"],"partial_direct_bound_mismatch")
        self.assertEqual(mid["mismatched_fields"],["high"])
        self.assertEqual(got["top"][0]["status"],"blocked_conflict")
    def test_partial_constraints_reach_top_without_middle(self):
        req=fixture();req["exports"][0]=chart("fine",[row(i) for i in range(300) if i!=65],1)
        req["exports"][1]=chart("middle",[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30) if i!=60],30)
        top=oracle([row(i) for i in range(300)]);req["exports"][2]=chart("top",[(top[0],top[1],top[2]-1,*top[3:])],300)
        got=run(req);self.assertEqual(got["middle"][2]["status"],"incomplete")
        self.assertEqual(got["top"][0]["status"],"blocked_conflict")
        self.assertEqual(got["top"][0]["first_conflict"]["reason"],"partial_direct_bound_mismatch")
    def test_partial_count_lower_bound(self):
        req=fixture();req["exports"][0]=chart("fine",[row(i) for i in range(300) if i!=65],1)
        mids=[oracle([row(j) for j in range(i,i+30)]) for i in range(0,300,30)]
        m=mids[2];mids[2]=(*m[:5],0)
        req["exports"][1]=chart("middle",mids,30)
        got=run(req);self.assertEqual(got["middle"][2]["mismatched_fields"],["observation_count"])
        self.assertEqual(got["middle"][2]["status"],"blocked_conflict")
    def test_exact_fractional_transitive(self):
        from decimal import Decimal
        rows=[(i,Decimal("0.003"),Decimal("0.010"),Decimal("-0.005"),Decimal("0.004") if i%2 else Decimal("0.006"),1) for i in range(300)]
        got=run(fixture(rows));top=got["top"][0]
        self.assertEqual(top["status"],"corroborated")
        self.assertEqual(top["effective"],["3/1000","1/100","-1/200","1/250",300])
    def test_parent_limit_exact_and_pin_tamper(self):
        import tempfile,shutil
        rows=[(t,100,120,90,101,1) for t in range(0,300*128,300)]
        req={"schema":"AQ02-V3-hierarchy-1","exports":[chart("top",rows,300,window=(0,300*128))]}
        got=run(req);self.assertEqual(got["summary"]["parent_windows"],128)
        self.assertTrue(all(x["status"]=="direct_only" and not x["finest_supported"] for x in got["top"]))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for n in ("hierarchy.py","aq02_pinned.py","aq03_pinned.py","aq04_pinned.py"):shutil.copyfile(CLI.with_name(n),p/n)
            f=p/"aq03_pinned.py";f.write_bytes(f.read_bytes()+b"\n#tamper")
            out=subprocess.run([sys.executable,"-B",str(p/"hierarchy.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,2);self.assertEqual(json.loads(out.stdout)["error"],"pinned_source_mismatch")
if __name__=="__main__":unittest.main(verbosity=2)
