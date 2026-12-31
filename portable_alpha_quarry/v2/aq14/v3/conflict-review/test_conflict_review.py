"""Fixed CLI review annotation tests with independent SHA/identity checks."""
import copy,hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
def compact(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
def sha(x):return hashlib.sha256(compact(x)).hexdigest()
def receipt(reg="2026-01-02T00:00:00Z",version=3,local="2026-01-05T00:00:00Z",retrieved="2026-01-04T00:00:00Z",upper=False):
    doi="10.99999/AQ14-SYNTHETIC" if upper else "10.99999/aq14-synthetic"
    return {"local_recorded_at":local,"receipt":{"content_type":"application/vnd.api+json","expected_doi":doi,
            "http_status":200,"request_url":"https://api.datacite.org/dois/10.99999/aq14-synthetic",
            "response":{"data":{"attributes":{"created":"2026-01-01T00:00:00Z","doi":doi,"metadataVersion":version,
            "registered":reg,"state":"findable","types":{"resourceTypeGeneral":"Dataset"},"updated":"2026-01-03T00:00:00Z"},
            "id":doi,"type":"dois"}},"retrieved_at":retrieved}}
def req(audit,annotations=()):return {"operation":"annotate_conflicts","audit_input":audit,"annotations":list(annotations)}
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("conflict_review.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def run(r):
    rc,o=invoke(r);assert rc==0,(rc,o);return o
def annotation(audit,o,i,action="acknowledge",note=None):
    c=o["audit"]["cohorts"][i]
    return {"input_set_sha256":sha(audit),"audit_sha256":sha(o["audit"]),"doi":o["audit"]["doi"],"cohort_index":i,
            "cohort_sha256":sha(c),"state_sha256s":sorted(sha(s["selected"]) for s in c["states"]),"action":action,"note":note}
class ReviewTests(unittest.TestCase):
    def test_conflict_annotation_does_not_change_evidence(self):
        a={"receipts":[receipt(),receipt("2026-01-02T12:00:00Z"),receipt(None),receipt()]}
        before=run(req(a));self.assertEqual(before["unannotated_conflict_count"],1)
        c=before["audit"]["cohorts"][0]
        self.assertEqual(c["status"],"contradictory_selected_state");self.assertEqual(c["distinct_state_count"],3)
        note=annotation(a,before,0,"note","Acknowledge disagreement; no resolution")
        after=run(req(a,[note]))
        self.assertEqual(after["audit"],before["audit"])
        self.assertEqual(after["input_set_sha256"],sha(a));self.assertEqual(after["audit_sha256"],sha(before["audit"]))
        r=after["reviews"][0];self.assertEqual(r["cohort_sha256"],sha(c));self.assertEqual(r["state_sha256s"],sorted(sha(s["selected"]) for s in c["states"]))
        self.assertEqual(r["annotation"]["annotation_sha256"],sha(note))
        self.assertEqual(after["annotated_conflict_count"],1);self.assertFalse(r["resolved"])
        self.assertIsNone(r["selected_winner"]);self.assertIsNone(after["audit"]["aq01_handoff"])
    def test_unannotated_conflicts_and_unknown_only(self):
        a={"receipts":[receipt(),receipt("2026-01-02T12:00:00Z"),receipt(version=4),receipt("2026-01-02T12:00:00Z",version=4),receipt(None,version=5),receipt(version=5),receipt(version=6)]}
        before=run(req(a));self.assertEqual(before["hard_conflict_count"],2)
        after=run(req(a,[annotation(a,before,1,"defer","Review later")]))
        self.assertEqual(after["unannotated_conflict_count"],1);self.assertEqual([r["annotation"] is not None for r in after["reviews"]],[False,True])
        self.assertEqual(after["audit"]["cohorts"][2]["status"],"selected_state_divergence_unknown")
        for i in (2,3):self.assertEqual(invoke(req(a,[annotation(a,before,i)]))[0],2)
    def test_stale_or_malformed_binding_refused(self):
        a={"receipts":[receipt(),receipt("2026-01-02T12:00:00Z")]};o=run(req(a));n=annotation(a,o,0)
        for field,value in (("input_set_sha256","0"*64),("audit_sha256","0"*64),("doi","10.99999/AQ14-SYNTHETIC"),
                           ("cohort_index",True),("cohort_index",1),("cohort_sha256","0"*64),("state_sha256s",n["state_sha256s"][:1]),
                           ("state_sha256s",list(reversed(n["state_sha256s"]))),("action","select"),("note","line\nbreak"),("note","x"*257)):
            z=copy.deepcopy(n);z[field]=value
            self.assertEqual(invoke(req(a,[z]))[0],2)
        z=copy.deepcopy(n);z["selected_winner"]=n["state_sha256s"][0];self.assertEqual(invoke(req(a,[z]))[0],2)
        z=copy.deepcopy(n);z["action"]="note";self.assertEqual(invoke(req(a,[z]))[0],2)
        self.assertEqual(invoke(req(a,[n,n]))[0],2)
        changed=copy.deepcopy(a);changed["receipts"][0]["local_recorded_at"]="2026-01-06T00:00:00Z"
        self.assertEqual(invoke(req(changed,[n]))[0],2)
        self.assertEqual(invoke(req({"receipts":list(reversed(a["receipts"]))},[n]))[0],2)
    def test_explicit_source_mismatch_and_json(self):
        a={"receipts":[receipt(),receipt("2026-01-02T12:00:00Z")]}
        bad=copy.deepcopy(a);bad["receipts"][1]["receipt"]["request_url"]="https://other.example.invalid"
        self.assertEqual(invoke(req(bad))[0],2)
        bad=copy.deepcopy(a);bad["receipts"][1]["local_recorded_at"]="2026-01-01T00:00:00Z"
        self.assertEqual(invoke(req(bad))[0],2)
        self.assertEqual(invoke(None,raw='{"operation":"annotate_conflicts","operation":"annotate_conflicts"}')[0],2)
    def test_independent_seeded_state_identity(self):
        rng=random.Random(1403)
        options=[None,"2026-01-02T00:00:00Z","2026-01-02T12:00:00Z"]
        for i in range(20):
            vals=[rng.choice(options) for _ in range(rng.randrange(2,6))]
            a={"receipts":[receipt(v,upper=bool(rng.getrandbits(1))) for v in vals]}
            o=run(req(a));expected=len(set(v for v in vals if v is not None))>1
            self.assertEqual(o["hard_conflict_count"],int(expected))
            cohort=o["audit"]["cohorts"][0]
            self.assertEqual(cohort["distinct_state_count"],len(set(vals)))
            self.assertEqual(sorted(x for s in cohort["states"] for x in s["occurrence_indices"]),list(range(len(vals))))
            for state in cohort["states"]:self.assertEqual(state["selected_sha256"],sha(state["selected"]))
            if expected:
                r=run(req(a,[annotation(a,o,0,"acknowledge","Synthetic")]))
                self.assertEqual(r["audit"],o["audit"]);self.assertEqual(r["reviews"][0]["cohort_sha256"],sha(cohort))
    def test_boundary_32_receipts(self):
        a={"receipts":[receipt(v,version=i) for i in range(16) for v in ("2026-01-02T00:00:00Z","2026-01-02T12:00:00Z")]}
        o=run(req(a));self.assertEqual(o["hard_conflict_count"],16)
        r=run(req(a,[annotation(a,o,i,"defer") for i in range(16)]))
        self.assertEqual(r["annotated_conflict_count"],16);self.assertEqual(r["unannotated_conflict_count"],0)
        a["receipts"].append(receipt());self.assertEqual(invoke(req(a))[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ReviewTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
