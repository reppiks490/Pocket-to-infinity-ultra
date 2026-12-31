import csv, io, json, unittest, subprocess, sys, random, hashlib, datetime as dt
from pathlib import Path

CLI = Path(__file__).with_name("chart_lineage.py")
def ts(s): return dt.datetime.fromtimestamp(s,dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def chart(id, rows, kind="time", seconds=1, window=(0,60), unit="seconds", context="FICT-A", columns=(), count=True):
    out=io.StringIO(newline="")
    w=csv.writer(out,lineterminator="\n"); w.writerow(["time","open","high","low","close"]+(["observation_count"] if count else [])+list(columns))
    for t,o,h,l,c,n in rows:
        date=t if unit=="seconds" else t*1000 if unit=="milliseconds" else ts(t)
        w.writerow([date,o,h,l,c]+([n] if count else [])+[""]*len(columns))
    return {"id":id,"context":context,"kind":kind,"timestamp_unit":unit,"interval_seconds":seconds,"window_start":ts(window[0]),"window_end":ts(window[1]),"csv":out.getvalue()}
def row(t): return (t, 100+t%7, 115+t%9, 90+t%5, 102+t%7+(t%2), (t%4)+1)
def fine(start=0, end=60): return [row(t) for t in range(start,end)]
def oracle(rows):
    return [str(rows[0][1]),str(max(r[2] for r in rows)),str(min(r[3] for r in rows)),str(rows[-1][4]),sum(r[5] for r in rows)]
def coarse(rows):
    vals=oracle(rows); return [(rows[0][0],*vals)]
def fixture():
    rows=fine()
    return {"schema":"AQ02-V3-lineage-1","exports":[chart("A",rows[:40],columns=("Delta",)),chart("B",rows[30:],unit="milliseconds"),chart("C",coarse(rows),seconds=60,unit="iso"),chart("HA",rows,kind="heikin_ashi",seconds=None)]}
def run(req,code=0):
    data=json.dumps(req,separators=(",",":")).encode()
    p=subprocess.run([sys.executable,"-B",str(CLI)],input=data,capture_output=True,check=False)
    if p.returncode!=code: raise AssertionError((p.returncode,p.stdout,p.stderr))
    return json.loads(p.stdout)
class TestLineage(unittest.TestCase):
    def test_overlap_and_exact_minute(self):
        result=run(fixture()); m=result["minute_comparisons"][0]
        self.assertEqual(m["status"],"match")
        self.assertEqual(m["computed"],oracle(fine()))
        self.assertEqual(result["summary"]["identical_duplicate_slots"],10)
        self.assertEqual(result["summary"]["conflicting_slots"],0)
        self.assertEqual(result["summary"]["quarantined_exports"],1)
        self.assertEqual(m["fine_expected"],60)
        self.assertEqual(m["fine_usable"],60)
        self.assertEqual(result["exports"][0]["structure"]["columns"]["footprint"]["delta"],{"blank":40,"nonblank":0})
        self.assertFalse(result["exports"][1]["structure"]["columns"]["footprint_columns_present"])
    def test_conflict_withholds_entire_minute(self):
        req=fixture(); req["exports"][1]=chart("B",[(*r[:2],r[2]+(1 if r[0]==31 else 0),*r[3:]) for r in fine(30,60)])
        got=run(req)
        self.assertEqual(got["summary"]["conflicting_slots"],1)
        self.assertEqual(got["minute_comparisons"][0]["status"],"fine_conflict")
        self.assertIsNone(got["minute_comparisons"][0]["computed"])
        self.assertEqual(got["conflicts"][0]["timestamp"],ts(31))
    def test_gap_is_not_filled(self):
        req=fixture(); req["exports"][1]=chart("B",fine(41,60))
        m=run(req)["minute_comparisons"][0]
        self.assertEqual(m["status"],"fine_incomplete")
        self.assertEqual(m["fine_missing_timestamps"],[ts(40)])
        self.assertIsNone(m["computed"])
    def test_mismatch_coarse_and_unknown_count(self):
        req=fixture(); c=coarse(fine())[0]
        req["exports"][2]=chart("C",[(c[0],c[1],str(int(c[2])+1),*c[3:])],seconds=60)
        m=run(req)["minute_comparisons"][0]; self.assertEqual(m["status"],"mismatch");self.assertEqual(m["mismatched_fields"],["high"])
        req["exports"][2]=chart("C",[c],seconds=60,count=False)
        self.assertEqual(run(req)["minute_comparisons"][0]["status"],"ohlc_match_count_unavailable")
    def test_distinct_context_never_joined(self):
        req=fixture(); req["exports"][2]["context"]="OTHER"
        got=run(req)
        self.assertEqual({(m["context"],m["status"]) for m in got["minute_comparisons"]},{("FICT-A","coarse_missing"),("OTHER","fine_incomplete")})
    def test_custody_is_exact_and_complete(self):
        req=fixture(); got=run(req)
        for src,out in zip(req["exports"],got["exports"]):
            data=src["csv"].encode()
            self.assertEqual(out["custody"]["hashed_sha256"],hashlib.sha256(data).hexdigest())
            self.assertEqual(out["custody"]["hashed_bytes"],len(data))
            self.assertTrue(out["custody"]["logical_complete"])
            self.assertTrue(out["custody"]["eof_observed"])
    def test_synthetic_kind_quarantine_even_regular(self):
        req=fixture()
        for kind in ("tick","range","heikin_ashi","brick"):
            req["exports"]=[chart("X",fine(),kind=kind,seconds=None),chart("C",coarse(fine()),seconds=60)]
            got=run(req)
            self.assertEqual(got["exports"][0]["disposition"],"quarantined_declared_non_time")
            self.assertEqual(got["minute_comparisons"][0]["status"],"fine_incomplete")
    def test_strict_refusals(self):
        req=fixture(); req["exports"][1]["timestamp_unit"]="guess";self.assertEqual(run(req,2)["error"],"timestamp_unit")
        req=fixture(); req["exports"][0]["id"]="B";self.assertEqual(run(req,2)["error"],"duplicate_export_id")
        req=fixture();req["exports"][0]["window_end"]=ts(39);self.assertEqual(run(req,2)["error"],"outside_declared_window")
        req=fixture();req["exports"][0]["csv"]=req["exports"][0]["csv"].replace("0,100,115","0.5,100,105",1);self.assertEqual(run(req,2)["error"],"timestamp_alignment")
    def test_oracle_grid(self):
        rng=random.Random(770)
        for start in (-120,0,60,3600,86400):
            rows=[]
            for t in range(start,start+60):
                o=rng.randrange(-20,20);c=rng.randrange(-20,20)
                rows.append((t,o,max(o,c)+rng.randrange(1,4),min(o,c)-rng.randrange(1,4),c,rng.randrange(0,20)))
            split=rng.randrange(24,45); window=(start,start+60)
            req={"schema":"AQ02-V3-lineage-1","exports":[chart("A",rows[:split+2],window=window),chart("B",rows[split:],window=window),chart("C",coarse(rows),seconds=60,window=window)]}
            m=run(req)["minute_comparisons"][0]
            self.assertEqual(m["status"],"match");self.assertEqual(m["computed"],oracle(rows))
    def test_same_export_duplicate_witness(self):
        req=fixture(); req["exports"][0]=chart("A",fine(0,40)+[row(15)])
        got=run(req);self.assertEqual(got["summary"]["identical_duplicate_slots"],11)
        self.assertEqual(got["minute_comparisons"][0]["status"],"match")
    def test_counts_do_not_become_known_by_duplication(self):
        req=fixture()
        req["exports"][1]=chart("B",fine(30,60),count=False)
        m=run(req)["minute_comparisons"][0]
        self.assertEqual(m["status"],"ohlc_match_count_unavailable")
        self.assertIsNone(m["computed"][-1])
        got=run(req)
        self.assertEqual(got["summary"]["identical_duplicate_slots"],0)
        self.assertEqual(got["summary"]["nonconflicting_duplicate_slots"],10)
        req=fixture();req["exports"][1]=chart("B",[(t,o,h,l,c,n+(1 if t==31 else 0)) for t,o,h,l,c,n in fine(30,60)])
        self.assertEqual(run(req)["minute_comparisons"][0]["status"],"fine_conflict")
    def test_coarse_conflict_and_count_mismatch(self):
        req=fixture(); c=coarse(fine())[0]
        req["exports"].append(chart("D",[(c[0],*c[1:5],c[5]+1)],seconds=60))
        got=run(req);self.assertEqual(got["minute_comparisons"][0]["status"],"coarse_conflict")
        req["exports"].pop();req["exports"][2]=chart("C",[(c[0],*c[1:5],c[5]+1)],seconds=60)
        self.assertEqual(run(req)["minute_comparisons"][0]["mismatched_fields"],["observation_count"])
    def test_structural_brick_declared_time_quarantines(self):
        rows=[(t,100+t,101+t,100+t,101+t,1) for t in range(60)]
        req={"schema":"AQ02-V3-lineage-1","exports":[chart("X",rows),chart("C",coarse(rows),seconds=60)]}
        got=run(req);self.assertEqual(got["exports"][0]["disposition"],"quarantined_transformed_shape")
        self.assertEqual(got["minute_comparisons"][0]["status"],"fine_incomplete")
    def test_exact_fraction_prices(self):
        from fractions import Fraction
        rows=[(t,"0.01","0.1","-0.005","0.02" if t%2 else "0.03",1) for t in range(60)]
        req={"schema":"AQ02-V3-lineage-1","exports":[chart("X",rows),chart("C",[(0,"0.01","0.1","-0.005","0.02",60)],seconds=60)]}
        m=run(req)["minute_comparisons"][0];self.assertEqual(m["status"],"match")
        self.assertEqual(m["computed"],["1/100","1/10","-1/200","1/50",60])
    def test_bounds_and_numeric_refusal(self):
        req=fixture();req["exports"][0]["window_end"]=ts(10001);self.assertEqual(run(req,2)["error"],"window_alignment_or_limit")
        req=fixture();req["exports"][0]["csv"]=req["exports"][0]["csv"].replace(",1,\n",",-1,\n",1);self.assertEqual(run(req,2)["error"],"observation_count")
        req=fixture();req["exports"][3]["interval_seconds"]=1;self.assertEqual(run(req,2)["error"],"non_time_interval_forbidden")
        p=subprocess.run([sys.executable,"-B",str(CLI)],input=b'{"schema":"x","schema":"y","exports":[]}',capture_output=True)
        self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stdout)["error"],"duplicate_json_key")
    def test_exact_two_minutes_and_boundary(self):
        rows=fine(0,120)
        req={"schema":"AQ02-V3-lineage-1","exports":[chart("A",rows[:60],window=(0,60)),chart("B",rows[60:],window=(60,120),unit="milliseconds"),
             chart("C",coarse(rows[:60])+coarse(rows[60:]),seconds=60,window=(0,120))]}
        got=run(req)
        self.assertEqual([m["status"] for m in got["minute_comparisons"]],["match","match"])
        self.assertEqual([m["computed"] for m in got["minute_comparisons"]],[oracle(rows[:60]),oracle(rows[60:])])
        self.assertEqual(got["minute_comparisons"][0]["minute_end"],got["minute_comparisons"][1]["minute_start"])
    def test_pin_tamper_fails_closed(self):
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as d:
            dst=Path(d)
            for name in ("chart_lineage.py","aq02_pinned.py","aq03_pinned.py","aq04_pinned.py"):
                shutil.copyfile(CLI.with_name(name),dst/name)
            p=dst/"aq04_pinned.py"
            p.write_bytes(p.read_bytes()+b"\n# tamper")
            out=subprocess.run([sys.executable,"-B",str(dst/"chart_lineage.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(out.returncode,2);self.assertEqual(json.loads(out.stdout)["error"],"pinned_source_mismatch")
if __name__=="__main__": unittest.main(verbosity=2)
