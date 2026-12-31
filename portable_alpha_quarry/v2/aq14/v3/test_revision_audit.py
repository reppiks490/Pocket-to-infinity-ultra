"""CLI coverage for exact single-source revision receipt chronology."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
P=pathlib.Path(__file__).with_name("revision_audit.py")
def raw(version=3,created="2026-01-01T00:00:00Z",updated="2026-01-03T00:00:00Z",registered="2026-01-02T00:00:00.123Z",retrieval="2026-01-04T00:00:00Z"):
    return {"expected_doi":"10.99999/AQ14-SYNTHETIC","request_url":"https://api.datacite.org/dois/10.99999/aq14-synthetic","retrieved_at":retrieval,"http_status":200,"content_type":"application/vnd.api+json","response":{"data":{"id":"10.99999/aq14-synthetic","type":"dois","attributes":{"doi":"10.99999/AQ14-SYNTHETIC","types":{"resourceTypeGeneral":"Dataset"},"metadataVersion":version,"state":"findable","created":created,"registered":registered,"updated":updated}}}}
def request(raws,local=None,index=0):
    local=local or [f"2026-01-{10+i:02d}T00:00:00Z" for i in range(len(raws))]
    return {"editions":[{"receipt":r,"local_recorded_at":l} for r,l in zip(raws,local)],"handoff_index":index}
def cli(x):
    b=x if isinstance(x,bytes) else json.dumps(x).encode()
    r=subprocess.run([sys.executable,"-I","-B",str(P)],input=b,capture_output=True)
    return r.returncode,json.loads(r.stdout)
class Cases(unittest.TestCase):
    def ok(self,x):
        c,p=cli(x);self.assertEqual(c,0,p);return p
    def fail(self,x,e):
        c,p=cli(x);self.assertEqual(c,2,p);self.assertEqual(p.get("error"),e)
    def test_unchanged_normalized_lexical_and_handoff(self):
        a=raw();b=raw(retrieval="2026-01-04T00:00:00.000000Z",registered="2026-01-02T00:00:00.123000Z")
        b["expected_doi"]="10.99999/aq14-synthetic"
        p=self.ok(request([a,b],index=1))
        self.assertEqual(p["comparisons"][0]["selected_state"],"unchanged")
        self.assertEqual(p["comparisons"][0]["source_retrieval_order"],"equal")
        self.assertEqual(p["editions"][0]["selected_sha256"],p["editions"][1]["selected_sha256"])
        self.assertNotEqual(p["editions"][0]["canonical_input_sha256"],p["editions"][1]["canonical_input_sha256"])
        self.assertEqual(p["aq01_handoff"]["input"],{"receipts":[b],"records":[],"claims":[]})
        self.assertEqual(p["linked_dataset_rights"],"unknown");self.assertFalse(p["transport_authenticated"])
    def test_changed_and_returned_state(self):
        a=raw();b=raw(version=4,registered=None,updated="2026-01-05T00:00:00Z",retrieval="2026-01-06T00:00:00Z")
        c=raw(retrieval="2026-01-07T00:00:00Z")
        p=self.ok(request([a,b,c],index=2));x,y=p["comparisons"]
        self.assertEqual(x["selected_state"],"changed")
        self.assertEqual(set(x["changes"]),{"metadata_version","registered","updated"})
        self.assertEqual(y["selected_state"],"returned_to_prior")
        self.assertEqual(y["matching_prior_indices"],[0])
        self.assertEqual(y["metadata_version_order"],"decreased")
        self.assertEqual(y["updated_order"],"decreased")
    def test_reverted_descriptor_with_progressing_version(self):
        p=self.ok(request([raw(),raw(version=4,registered=None),raw(version=5)]))
        self.assertEqual(p["comparisons"][1]["selected_state"],"changed")
        self.assertEqual(p["comparisons"][1]["descriptor_state"],"returned_to_prior")
        self.assertEqual(p["comparisons"][1]["descriptor_matching_prior_indices"],[0])
        self.assertEqual(p["comparisons"][1]["metadata_version_order"],"increased")
    def test_late_source_and_local_order(self):
        a=raw(retrieval="2026-01-06T00:00:00Z");b=raw(retrieval="2026-01-04T00:00:00Z")
        p=self.ok(request([a,b]));self.assertEqual(p["comparisons"][0]["source_retrieval_order"],"decreased")
        self.fail(request([a,b],["2026-01-10T00:00:00Z"]*2),"local_order")
        self.fail(request([a,b],["2026-01-05T00:00:00Z","2026-01-11T00:00:00Z"]),"retrieval_after_local")
    def test_same_retrieval_different_metadata(self):
        p=self.ok(request([raw(),raw(4)]));self.assertIn("equal_claimed_retrieval_different_selected_state",p["comparisons"][0]["flags"])
    def test_pinned_checker_refusals(self):
        a=raw(); b=raw(updated="2026-01-05T00:00:00Z")
        self.fail(request([a,b]),"receipt_refused")
        b=raw(); b["response"]["data"]["attributes"]["rightsList"]=[]
        self.fail(request([a,b]),"receipt_refused")
        b=raw();b["expected_doi"]="10.99999/other";b["request_url"]="https://api.datacite.org/dois/10.99999/other";b["response"]["data"]["id"]="10.99999/other";b["response"]["data"]["attributes"]["doi"]="10.99999/other"
        self.fail(request([a,b]),"doi_mismatch")
    def test_limits_duplicate_and_types(self):
        self.fail(request([raw()]),"edition_count");self.fail(request([raw()]*17),"edition_count")
        self.fail(request([raw(),raw()],index=True),"handoff_index")
        self.fail(b'{"editions":[],"editions":[],"handoff_index":0}',"duplicate_json_key")
        self.fail(b" "*1048577,"input_limit")
    def test_boundary_and_aq01_subset(self):
        p=self.ok(request([raw()]*16,index=15));self.assertEqual(len(p["editions"]),16)
        self.assertTrue(p["aq01_handoff"]["doi_subset_compatible"])
        self.assertFalse(p["aq01_handoff"]["ready_for_execution"])
        def long_receipt():
            x=raw(); doi="10.99999/"+"a"*201
            x["expected_doi"]=doi;x["request_url"]="https://api.datacite.org/dois/"+doi
            x["response"]["data"]["id"]=doi;x["response"]["data"]["attributes"]["doi"]=doi
            return x
        p=self.ok(request([long_receipt(),long_receipt()]))
        self.assertFalse(p["aq01_handoff"]["doi_subset_compatible"])
        p=self.ok(request([raw(),raw(registered=None)]))
        b=raw(registered=None);del b["response"]["data"]["attributes"]["registered"]
        p=self.ok(request([raw(registered=None),b]))
        self.assertEqual(p["comparisons"][0]["selected_state"],"unchanged")
    def test_independent_state_oracle(self):
        versions=[3,4,4,3,5,3,3,6]
        p=self.ok(request([raw(x) for x in versions]))
        for i,obs in enumerate(p["comparisons"],1):
            expected="unchanged" if versions[i]==versions[i-1] else "returned_to_prior" if versions[i] in versions[:i-1] else "changed"
            self.assertEqual(obs["selected_state"],expected)
            self.assertEqual(obs["matching_prior_indices"],[j for j,v in enumerate(versions[:i]) if v==versions[i]])
        for a in p["editions"]:
            b=json.dumps(a["selected"],sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
            self.assertEqual(a["selected_sha256"],hashlib.sha256(b).hexdigest())
if __name__=="__main__":unittest.main()
