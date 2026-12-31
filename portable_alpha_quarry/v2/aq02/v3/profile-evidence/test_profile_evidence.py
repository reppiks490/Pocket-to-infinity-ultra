"""Actual fixed synthetic event profile CLI tests, independent exact Decimal oracle."""
import copy,decimal,json,random,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
D=decimal.Decimal
CLI_COUNT=0
ABSENT=object()
def event(id,t,p,v,side=ABSENT):
    r={"id":id,"timestamp_us":t,"price":p,"volume":v}
    if side is not ABSENT:r["side"]=side
    return r
def session(id,start,end,count=None,volume=None):return {"id":id,"start_us":start,"end_us":end,"declared_event_count":count,"declared_volume":volume}
def req(s,e,tick="0.25",origin="0.10"):
    return {"schema":"AQ02-V3-profile-evidence-1","synthetic_context":"fixture","timestamp_unit":"microseconds_utc",
            "tick_size":tick,"tick_origin":origin,"volume_unit":"synthetic_units","side_convention":"caller_labels_only",
            "poc_convention":"highest_positive_volume_all_ties_lowest_tick","sessions":s,"events":e}
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("profile_evidence.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=30)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def run(r):
    rc,o=invoke(r);assert rc==0,(rc,o);return o
class ProfileTests(unittest.TestCase):
    def test_half_open_tick_grid_poc_ties(self):
        s=[session("a",0,10,3,"6"),session("b",10,20,2,"2")]
        e=[event("a0",9,"0.10","2","buy"),event("a1",0,"0.1","1",None),event("a2",1,".35","3","sell")]
        # Strict lexical decimals need an integral digit.
        e[2]["price"]="0.35"
        e.extend([event("b0",10,"-0.15","2","unknown"),event("b1",19,"-0.15","0"),event("out1",20,"0.10","4","buy"),event("out2",-1,"0.35","3","sell")])
        o=run(req(s,e));a,b=o["sessions"]
        self.assertEqual((a["event_count"],a["total_volume"],a["control_status"]),(3,"6","match"))
        self.assertEqual(a["poc"]["tied_tick_indices"],[0,1]);self.assertEqual(a["poc"]["selected_tick_index"],0)
        self.assertEqual(a["poc"]["selected_price"],"1/10")
        self.assertEqual(a["levels"][0]["side_buckets"]["null"]["volume"],"1")
        self.assertIsNone(a["complete_side_delta"]);self.assertEqual(a["classified_net_volume"],"-1")
        self.assertEqual(b["levels"][0]["tick_index"],-1);self.assertEqual(b["side_buckets"]["unknown"]["volume"],"2")
        self.assertEqual(b["side_buckets"]["absent"]["event_count"],1)
        self.assertEqual(o["out_of_session"]["total_volume"],"7");self.assertEqual(o["conservation"]["input_volume"],"15")
        self.assertTrue(o["conservation"]["volume_conserved"])
    def test_complete_side_and_zero_volume(self):
        s=[session("a",0,10),session("b",10,20),session("c",20,30)]
        e=[event("x",1,"0.10","2.5","buy"),event("y",2,"0.35","0.5","sell"),event("z",11,"0.10","0","unknown")]
        o=run(req(s,e));a,b,c=o["sessions"]
        self.assertEqual(a["complete_side_delta"],"2");self.assertTrue(a["complete_event_side_labels"])
        self.assertIsNone(b["poc"]["selected_tick_index"]);self.assertEqual(b["profile_status"],"zero_volume_only")
        self.assertTrue(b["complete_volume_side_assignment"]);self.assertFalse(b["complete_event_side_labels"])
        self.assertIsNone(b["complete_side_delta"]);self.assertEqual(c["profile_status"],"empty_supplied")
        self.assertEqual(a["bid_ask_status"],"not_supplied_not_inferred")
    def test_declared_controls_mismatch_and_partial(self):
        s=[session("a",0,10,2,"5"),session("b",10,20,None,"0")]
        o=run(req(s,[event("x",1,"0.10","3","buy")]))
        a,b=o["sessions"];self.assertEqual(a["control_status"],"mismatch")
        self.assertEqual((a["declared_count_delta"],a["declared_volume_delta"]),(-1,"-2"))
        self.assertEqual(b["control_status"],"partial_match")
    def test_refusals(self):
        r=req([session("a",0,10)],[event("x",1,"0.10","2","buy")])
        changes=(lambda x:x["events"].append(copy.deepcopy(x["events"][0])),
                 lambda x:x["events"][0].update(price="0.11"),
                 lambda x:x["events"][0].update(volume="-1"),
                 lambda x:x["events"][0].update(volume=2),
                 lambda x:x["events"][0].update(timestamp_us=True),
                 lambda x:x["events"][0].update(side="bid"),
                 lambda x:x["events"][0].update(ohlc=[1,2,3,4]),
                 lambda x:x["sessions"].append(session("b",9,11)),
                 lambda x:x.update(tick_size="0"),
                 lambda x:x.update(poc_convention="vendor"),
                 lambda x:x["sessions"][0].update(declared_event_count=True))
        for m in changes:
            c=copy.deepcopy(r);m(c);self.assertEqual(invoke(c)[0],2)
        self.assertEqual(invoke(None,raw='{"schema":"a","schema":"b"}')[0],2)
    def test_seeded_independent_decimal_oracle(self):
        rng=random.Random(212);origin=D("0.10");tick=D("0.25")
        for _ in range(24):
            ev=[];expected=[{},{}];outside=D(0)
            for i in range(rng.randrange(1,20)):
                t=rng.randrange(-2,22);k=rng.randrange(-3,4);v=D(rng.randrange(9))/D(10)
                side=rng.choice(["buy","sell","unknown",None,ABSENT])
                ev.append(event(str(i),t,str(origin+k*tick),str(v),side))
                if not 0<=t<20:outside+=v;continue
                g=expected[t//10].setdefault(k,[D(0),0,{b:[0,D(0)] for b in ("buy","sell","absent","null","unknown")}]);g[0]+=v;g[1]+=1
                label="absent" if side is ABSENT else "null" if side is None else side
                g[2][label][0]+=1;g[2][label][1]+=v
            o=run(req([session("a",0,10),session("b",10,20)],ev))
            self.assertEqual(F(o["out_of_session"]["total_volume"]),F(outside))
            for a,exp in zip(o["sessions"],expected):
                self.assertEqual({g["tick_index"]:(F(g["total_volume"]),g["event_count"]) for g in a["levels"]},{k:(F(v),n) for k,(v,n,_) in exp.items()})
                for level in a["levels"]:
                    expected_buckets=exp[level["tick_index"]][2]
                    self.assertEqual({key:(value["event_count"],F(value["volume"])) for key,value in level["side_buckets"].items()},{key:(count,F(vol)) for key,(count,vol) in expected_buckets.items()})
                high=max((v for v,n,_ in exp.values()),default=D(0));ties=sorted(k for k,(v,n,_) in exp.items() if v==high and high>0)
                self.assertEqual(a["poc"]["tied_tick_indices"],ties)
                self.assertEqual(a["poc"]["selected_tick_index"],ties[0] if ties else None)
    def test_input_reorder_and_explicit_classification(self):
        e=[event("x",5,"0.10","3","buy"),event("y",1,"0.10","1","sell")]
        a=run(req([session("a",0,10)],e));b=run(req([session("a",0,10)],list(reversed(e))))
        self.assertEqual(a["sessions"],b["sessions"]);self.assertNotEqual(a["input_sha256"],b["input_sha256"])
        self.assertEqual(a["sessions"][0]["complete_side_delta"],"2")
    def test_bounds(self):
        e=[event(str(i),1,"0.10","1") for i in range(10000)]
        o=run(req([session("a",0,10)],e));self.assertEqual(o["sessions"][0]["event_count"],10000)
        e.append(event("extra",1,"0.10","1"));self.assertEqual(invoke(req([session("a",0,10)],e))[0],2)
        e=[event(str(i),1,str(i),"1") for i in range(4096)]
        o=run(req([session("a",0,10)],e,tick="1",origin="0"));self.assertEqual(len(o["sessions"][0]["levels"]),4096)
        e.append(event("extra",1,"4096","1"));self.assertEqual(invoke(req([session("a",0,10)],e,tick="1",origin="0"))[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ProfileTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
