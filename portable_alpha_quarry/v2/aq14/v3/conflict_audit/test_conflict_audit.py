"""Synthetic same-DOI/time/version conflict cohort oracles."""
import hashlib,json,pathlib,random,subprocess,sys,unittest
P=pathlib.Path(__file__).with_name("conflict_audit.py")
def compact(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha(x):return hashlib.sha256(compact(x)).hexdigest()
def raw(version=3,registered="2026-01-02T00:00:00Z",updated="2026-01-03T00:00:00Z",retrieval="2026-01-04T00:00:00Z"):
    return {"expected_doi":"10.99999/AQ14-SYNTHETIC","request_url":"https://api.datacite.org/dois/10.99999/aq14-synthetic","retrieved_at":retrieval,"http_status":200,"content_type":"application/vnd.api+json","response":{"data":{"id":"10.99999/aq14-synthetic","type":"dois","attributes":{"doi":"10.99999/AQ14-SYNTHETIC","types":{"resourceTypeGeneral":"Dataset"},"metadataVersion":version,"state":"findable","created":"2026-01-01T00:00:00Z","registered":registered,"updated":updated}}}}
def req(rs,times=None):
    return {"receipts":[{"receipt":r,"local_recorded_at":l} for r,l in zip(rs,times or ["2026-01-05T00:00:00Z"]*len(rs))]}
def cli(x):
    p=subprocess.run([sys.executable,"-I","-B",str(P)],input=x if isinstance(x,bytes) else compact(x),capture_output=True,timeout=30)
    return p.returncode,json.loads(p.stdout)
class Cases(unittest.TestCase):
    def ok(self,x):
        c,p=cli(x);self.assertEqual(c,0,p);self.assertIsNone(p["selected_winner"]);self.assertIsNone(p["aq01_handoff"]);return p
    def refuse(self,x,reason):
        c,p=cli(x);self.assertEqual(c,2,p);self.assertEqual(p["error"],reason);self.assertNotIn("cohorts",p)
    def test_exact_conflict_and_unknown(self):
        a,b,c=raw(),raw(registered="2026-01-02T12:00:00Z"),raw(registered=None)
        p=self.ok(req([a,b,c,a]));g=p["cohorts"][0]
        self.assertEqual(g["status"],"contradictory_selected_state");self.assertEqual(g["occurrence_indices"],[0,1,2,3])
        self.assertEqual(g["distinct_state_count"],3);self.assertEqual(g["distinct_input_count"],3)
        self.assertEqual(g["hard_conflict_fields"],["registered"]);self.assertEqual(g["unknown_vs_known_fields"],["registered"])
        self.assertEqual({x["value"]:x["occurrence_indices"] for x in g["field_alternatives"]["registered"]},
          {"2026-01-02T00:00:00.000000Z":[0,3],"2026-01-02T12:00:00.000000Z":[1],None:[2]})
        self.assertEqual(p["linked_dataset_rights"],"unknown")
    def test_lexical_copies(self):
        a=raw();b=raw(registered="2026-01-02T00:00:00.000000Z",retrieval="2026-01-04T00:00:00.000000Z")
        b["expected_doi"]="10.99999/aq14-synthetic";p=self.ok(req([a,a,b]));g=p["cohorts"][0]
        self.assertEqual(g["status"],"consistent_selected_state")
        self.assertEqual(g["distinct_state_count"],1);self.assertEqual(g["distinct_input_count"],2)
        self.assertEqual(g["states"][0]["exact_input_copy_groups"],[{"canonical_input_sha256":h,"occurrence_indices":indices} for h,indices in sorted([(sha(a),[0,1]),(sha(b),[2])])])
        self.assertEqual(g["hard_conflict_fields"],[])
    def test_unknown_not_hard_contradiction(self):
        p=self.ok(req([raw(),raw(registered=None)]));g=p["cohorts"][0]
        self.assertEqual(g["status"],"selected_state_divergence_unknown");self.assertEqual(g["hard_conflict_fields"],[])
        self.assertEqual(g["unknown_vs_known_fields"],["registered"])
    def test_cohort_isolation_and_local_order(self):
        p=self.ok(req([raw(4),raw(),raw(retrieval="2026-01-05T00:00:00Z"),raw(registered=None)],["2026-01-06T00:00:00Z","2026-01-05T00:00:00Z","2026-01-06T00:00:00Z","2026-01-05T00:00:00Z"]))
        self.assertEqual([g["occurrence_indices"] for g in p["cohorts"]],[[1,3],[0],[2]])
        self.assertEqual(p["same_claimed_time_multiple_versions"],[{"claimed_retrieved_at":"2026-01-04T00:00:00.000000Z","metadata_versions":[3,4],"cohort_indices":[0,1]}])
        self.assertEqual(p["cohorts"][1]["status"],"singleton")
    def test_independent_hashes(self):
        a=raw();b=raw(updated="2026-01-03T12:00:00Z");p=self.ok(req([a,b]))
        for i,r in enumerate([a,b]):
            e=p["occurrences"][i];self.assertEqual(e["canonical_input_sha256"],sha(r))
            self.assertEqual(e["selected_sha256"],sha(e["selected"]))
        self.assertEqual(p["cohorts"][0]["hard_conflict_fields"],["updated"])
    def test_refusals(self):
        a=raw(); b=raw();b["response"]["data"]["attributes"]["state"]="draft"
        self.refuse(req([a,b]),"receipt_refused")
        self.refuse(req([a,a],["2026-01-03T00:00:00Z","2026-01-05T00:00:00Z"]),"retrieval_after_local")
        b=raw();b["expected_doi"]="10.99999/other";b["request_url"]="https://api.datacite.org/dois/10.99999/other";b["response"]["data"]["id"]="10.99999/other";b["response"]["data"]["attributes"]["doi"]="10.99999/other"
        self.refuse(req([a,b]),"doi_mismatch")
        self.refuse(b'{"receipts":[],"receipts":[]}',"duplicate_json_key")
        self.refuse(req([a]),"receipt_count");self.refuse(req([a]*33),"receipt_count")
        self.refuse(b" "*1048577,"input_limit")
    def test_boundary_and_optional_unknown(self):
        a=raw(registered=None);b=raw(registered=None);del b["response"]["data"]["attributes"]["registered"]
        p=self.ok(req([a,b]*16));g=p["cohorts"][0]
        self.assertEqual(g["distinct_state_count"],1);self.assertEqual(g["distinct_input_count"],2);self.assertEqual(len(g["occurrence_indices"]),32)
    def test_seeded_partition_oracle(self):
        rng=random.Random(1402)
        for _ in range(24):
            values=[(rng.choice([1,2,3]),rng.choice([None,"2026-01-02T00:00:00Z","2026-01-02T12:00:00Z"])) for i in range(rng.randrange(2,15))]
            p=self.ok(req([raw(v,t) for v,t in values]))
            expected={}
            for i,(v,t) in enumerate(values):expected.setdefault(v,[]).append(i)
            self.assertEqual([g["occurrence_indices"] for g in p["cohorts"]],[expected[v] for v in sorted(expected)])
            for g,v in zip(p["cohorts"],sorted(expected)):
                members=expected[v]; distinct={values[i][1] for i in members}
                self.assertEqual(g["distinct_state_count"],len(distinct))
                known=distinct-{None}; status="singleton" if len(members)==1 else "contradictory_selected_state" if len(known)>1 else "selected_state_divergence_unknown" if len(distinct)>1 else "consistent_selected_state"
                self.assertEqual(g["status"],status)
                self.assertEqual(sorted(j for state in g["states"] for j in state["occurrence_indices"]),members)
if __name__=="__main__":unittest.main()
