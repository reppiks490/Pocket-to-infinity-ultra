import unittest,json,subprocess,sys
from pathlib import Path
from reconcile import audit,MAX_CLAIMS,MAX_INPUT_BYTES

def c(source,value,rev="r1",unit="m",start="2026-01-01T00:00:00Z",end="2026-01-01T00:01:00Z",measurement="m1"):
    return dict(source_id=source,revision_id=rev,value=value,measurement_id=measurement,window_start=start,window_end=end,unit=unit)
def spec(claims,tolerance="0.1"):return {"claims":claims,"tolerance":tolerance}
class AuditTests(unittest.TestCase):
    def test_exact_decimal_and_boundary(self):
        r=audit(spec([c("a","0.1"),c("b","0.2")]))
        g=r["groups"][0]
        self.assertEqual((g["minimum"],g["maximum"],g["spread"],g["cross_source_spread"]),("0.1","0.2","0.1","0.1"))
        self.assertTrue(g["comparable"]);self.assertFalse(g["tolerance_disagreement"])
        self.assertTrue(audit(spec([c("a","0.1"),c("b","0.2")],"0.099"))["groups"][0]["tolerance_disagreement"])
    def test_incompatible_contexts_not_compared(self):
        r=audit(spec([c("a","1"),c("b","100",unit="cm"),c("c","5",end="2026-01-01T00:02:00Z"),c("d","7",measurement="m2")]))
        self.assertEqual(len(r["groups"]),4)
        self.assertTrue(all(not g["comparable"] and g["cross_source_spread"] is None and g["tolerance_disagreement"] is None for g in r["groups"]))
    def test_same_source_ambiguity(self):
        r=audit(spec([c("a","0"),c("a","10","r2"),c("b","5")]))
        g=r["groups"][0]
        self.assertEqual(g["spread"],"10");self.assertEqual(g["cross_source_spread"],"5")
        self.assertEqual(g["ambiguous_sources"],["a"]);self.assertTrue(g["tolerance_disagreement"])
    def test_single_source_not_comparable(self):
        g=audit(spec([c("a","1"),c("a","2","r2")]))["groups"][0]
        self.assertFalse(g["comparable"]);self.assertEqual(g["ambiguous_sources"],["a"])
    def test_repeated_identical_revision(self):
        r=audit(spec([c("a","1.00"),c("a","1"),c("b","1")]))
        self.assertEqual(r["repeated_revisions"][0]["count"],2)
        self.assertEqual(r["conflicting_revisions"],[])
        self.assertEqual(r["groups"][0]["unique_claims"],2)
    def test_conflicting_revision(self):
        r=audit(spec([c("a","1"),c("a","2"),c("a","3",unit="cm"),c("b","1")]))
        self.assertEqual(len(r["conflicting_revisions"]),1)
        self.assertEqual(len(r["conflicting_revisions"][0]["variants"]),3)
        self.assertTrue(all(g["revision_conflict"] for g in r["groups"]))
    def test_precision_extreme_and_sign(self):
        a="99999999999999999999999999999999.99999999999999999999999999999999"
        b="-0.00000000000000000000000000000001"
        g=audit(spec([c("a",a),c("b",b)],"0"))["groups"][0]
        self.assertEqual(g["spread"],"100000000000000000000000000000000")
    def test_bad_values_and_tolerance(self):
        for v in [1,1.2,None,"NaN","Infinity","1e10"," 1","1.","1"*33,"0."+"1"*33]:
            with self.assertRaises(ValueError):audit(spec([c("a",v)]))
        for v in ["-1",1,"NaN"]:
            with self.assertRaises(ValueError):audit(spec([],v))
    def test_bad_context(self):
        for v in ["2026-01-01T00:00:00+00:00","2026-02-30T00:00:00Z","2026-01-01T00:00:00.1Z","2026-01-01T00:00:60Z","2026-01-01T00:01:00Z"]:
            with self.assertRaises(ValueError):audit(spec([c("a","1",start=v)]))
        with self.assertRaises(ValueError):audit(spec([c("a","1",unit="")]))
        x=c("a","1");x["extra"]=False
        with self.assertRaises(ValueError):audit(spec([x]))
    def test_determinism_and_bounds(self):
        a=spec([c("b","1"),c("a","2"),c("a","1","r2")]);x=audit(a);a["claims"].reverse()
        self.assertEqual(x,audit(a))
        with self.assertRaises(ValueError):audit(spec([c("a","1")]*(MAX_CLAIMS+1)))
    def test_ambient_decimal_context_independent(self):
        from decimal import localcontext
        a=spec([c("a","1.2345"),c("b","2.3456")]);expected=audit(a)
        with localcontext() as ctx:
            ctx.prec=2;ctx.Emax=1;ctx.Emin=-1
            self.assertEqual(audit(a),expected)
    def test_cli(self):
        argv=[sys.executable,str(Path(__file__).with_name("reconcile.py"))]
        raw=json.dumps(spec([c("a","1"),c("b","2")])).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

