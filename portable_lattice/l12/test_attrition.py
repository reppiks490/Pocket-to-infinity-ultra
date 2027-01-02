import json,subprocess,sys,unittest
from pathlib import Path
from attrition import audit, MAX_IDS, MAX_WAVES, MAX_ROWS, MAX_INPUT_BYTES

def spec(waves, records):
    return {"waves":waves,"records":[{"id":i,"wave":w,"eligible":e,"observed":o} for i,w,e,o in records]}

class AuditTests(unittest.TestCase):
    def test_all_states_and_denominator(self):
        d=spec(["w0","w1"],[("a","w0",True,True),("b","w0",True,False),("c","w0",False,False),("d","w1",True,True)])
        r=audit(d)
        w=r["waves"][0]
        self.assertEqual(w["counts"],{"eligible_observed":1,"eligible_missing":1,"ineligible":1,"unknown":1})
        self.assertEqual(w["eligible_denominator"],2)
        self.assertEqual(w["observed_fraction"],{"numerator":1,"denominator":2})
        self.assertEqual(w["baseline_enrolled"],["a"])
        self.assertEqual(r["waves"][1]["later_entrants"],["d"])
        self.assertEqual(r["counts"]["ids"],4)
    def test_return_after_gap(self):
        d=spec(["a","b","c","d","e"],[("x","a",True,True),("x","b",True,False),("x","c",False,False),("x","e",True,True)])
        r=audit(d)
        self.assertEqual(r["waves"][4]["returned"],[{"id":"x","previous_observed_wave":"a","gap":[{"wave":"b","state":"eligible_missing"},{"wave":"c","state":"ineligible"},{"wave":"d","state":"unknown"}]}])
        self.assertEqual(r["waves"][4]["later_entrants"],[])
    def test_unknown_not_explicit_missing_and_return(self):
        r=audit(spec(["0","1","2"],[("a","0",True,True),("a","2",True,True)]))
        self.assertEqual(r["waves"][1]["counts"]["unknown"],1)
        self.assertEqual(r["waves"][1]["eligible_denominator"],0)
        self.assertEqual(r["waves"][1]["observed_fraction"],{"numerator":0,"denominator":0})
        self.assertEqual(r["waves"][2]["returned"][0]["gap"],[{"wave":"1","state":"unknown"}])
    def test_transitions_conservation(self):
        r=audit(spec(["0","1"],[("a","0",True,True),("a","1",True,False),("b","0",False,False),("b","1",True,True),("c","0",True,False)]))
        t=r["transitions"][0]["matrix"]
        self.assertEqual(t["eligible_observed"]["eligible_missing"],1)
        self.assertEqual(t["ineligible"]["eligible_observed"],1)
        self.assertEqual(t["eligible_missing"]["unknown"],1)
        for state,n in r["waves"][0]["counts"].items():
            self.assertEqual(sum(t[state].values()),n)
        for state,n in r["waves"][1]["counts"].items():
            self.assertEqual(sum(t[s][state] for s in t),n)
    def test_consecutive_observation_not_return(self):
        r=audit(spec(["0","1","2"],[("a","0",True,True),("a","1",True,True),("a","2",True,True)]))
        self.assertEqual(r["waves"][2]["returned"],[])
        self.assertEqual(r["waves"][2]["later_entrants"],[])
    def test_never_observed_not_enrolled(self):
        r=audit(spec(["0","1"],[("a","0",True,False),("a","1",False,False)]))
        self.assertEqual(r["counts"]["never_observed"],1)
        self.assertEqual(r["waves"][0]["baseline_enrolled"],[])
    def test_empty(self):
        r=audit(spec(["0"],[]))
        self.assertEqual(r["counts"]["ids"],0)
        self.assertEqual(r["waves"][0]["eligible_denominator"],0)
    def test_order_and_determinism(self):
        d=spec(["z","a"],[("b","a",True,True),("a","z",True,True)])
        r=audit(d)
        self.assertEqual([w["wave"] for w in r["waves"]],["z","a"])
        d["records"].reverse()
        self.assertEqual(r,audit(d))
    def test_refuse_duplicates_and_ineligible_observed(self):
        d=spec(["0"],[("a","0",True,True)]*2)
        with self.assertRaisesRegex(ValueError,"duplicate_record"):audit(d)
        with self.assertRaisesRegex(ValueError,"observed_ineligible"):audit(spec(["0"],[("a","0",False,True)]))
    def test_refuse_malformed(self):
        for d in [spec([],[]),spec(["0","0"],[]),spec(["0"],[("a","x",True,False)]),
                  spec(["0"],[("a","0",1,False)]),spec(["0"],[("a","0",True,0)]),
                  spec(["0"],[(None,"0",True,True)]),spec(["0"],[("","0",True,True)]),spec(["\ud800"],[])]:
            with self.assertRaises(ValueError):audit(d)
        d=spec(["0"],[("a","0",True,True)]);d["records"][0]["ignored"]=1
        with self.assertRaises(ValueError):audit(d)
    def test_bounds(self):
        with self.assertRaises(ValueError):audit(spec([str(x) for x in range(MAX_WAVES+1)],[]))
        with self.assertRaises(ValueError):audit(spec(["0"],[(str(x),"0",True,True) for x in range(MAX_IDS+1)]))
        with self.assertRaises(ValueError):audit(spec(["0"],[("x","0",True,True)]*(MAX_ROWS+1)))
    def test_cli(self):
        argv=[sys.executable,str(Path(__file__).with_name("attrition.py"))]
        raw=json.dumps(spec(["0","1"],[("a","1",True,True)])).encode()
        a=subprocess.run(argv,input=raw,capture_output=True,check=True)
        b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout)
        self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for raw in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=raw,capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("error",json.loads(r.stdout))
            self.assertEqual(r.stderr,b"")
if __name__=="__main__":unittest.main()

