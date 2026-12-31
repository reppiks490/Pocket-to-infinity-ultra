import copy,hashlib,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent;CLI=HERE/"review_staleness.py"
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode())
def ev(id,kind,file,commit):
    raw=(HERE/file).read_text();return {"id":id,"type":kind,"receipt_json":raw,"sha256":sha(raw.encode()),"source_commit":commit}
def claim(id,e):return {"id":id,"statement":"Synthetic assertion "+id,"references":[{"evidence_id":e["id"],"type":e["type"],"sha256":e["sha256"]}]}
def review(c,i=0):
    r=c["references"][i]
    return {"claim_id":c["id"],"claim_sha256":digest(c),"reference_index":i,"reference_sha256":digest(r),"evidence_sha256":r["sha256"],"disposition":"acknowledged"}
def fixture():
    p=ev("paired","aq04-paired","aq04-example.json","b425042e931c968d49aea9682ef9b90fe5490b5d")
    c=ev("contrast","aq08-contrast","aq08-example.json","269f98f5df85e0572abfdf2dc22c5477941b75ef")
    d=ev("dossier","aq01-revision","aq01-example.json","bb022d24b3bb1eccf4b39a7ec82547446bf6cc64")
    old={"title":"Synthetic evidence reviews","evidence":[p,c,d],"claims":[claim("a",p),claim("b",c),claim("c",d),claim("removed",d)]}
    new=copy.deepcopy(old);pnew=new["evidence"][0];pnew["receipt_json"]+=" ";pnew["sha256"]=sha(pnew["receipt_json"].encode())
    new["evidence"][1]["id"]="contrast-new";new["claims"]=[claim("a",pnew),claim("b",new["evidence"][1]),claim("c",d),claim("introduced",d)]
    return {"schema":"AQ12-V3-B-review-staleness-1","old":old,"new":new,"reviews":[review(x) for x in old["claims"]]}
def run(obj,code=0):
    p=subprocess.run([sys.executable,"-B",str(CLI)],input=json.dumps(obj).encode(),capture_output=True)
    if p.returncode!=code:raise AssertionError((p.returncode,p.stdout[:1000],p.stderr))
    return json.loads(p.stdout)
class TestReviewStaleness(unittest.TestCase):
    def test_changed_relabel_unchanged_removed_introduced(self):
        got=run(fixture());r={x["claim_id"]:x for x in got["reference_ledger"]}
        self.assertEqual(r["a"]["binding_change"],"same_id_digest_changed")
        self.assertEqual(r["a"]["review_state"],"requires_rereview")
        self.assertEqual(r["b"]["binding_change"],"identical_receipt_relabel")
        self.assertEqual(r["b"]["review_state"],"requires_rereview")
        self.assertEqual(r["c"]["review_state"],"previous_exact_acknowledgement")
        self.assertEqual(r["removed"]["review_state"],"historical_removed")
        self.assertEqual(r["introduced"]["review_state"],"unreviewed")
        self.assertEqual(got["summary"]["current_requires_rereview"],2)
        self.assertFalse(got["automatic_review_migration"])
    def test_same_id_stale_expected_digest_not_linked(self):
        req=fixture();req["new"]["claims"][0]=copy.deepcopy(req["old"]["claims"][0])
        r=next(x for x in run(req)["reference_ledger"] if x["claim_id"]=="a")
        self.assertEqual(r["current_link_status"],"reference_identity_mismatch")
        self.assertEqual(r["review_state"],"requires_rereview")
        self.assertEqual(r["binding_change"],"same_id_digest_changed")
    def test_statement_change_invalidates_all_dependent_reviews(self):
        req=fixture();req["new"]["claims"][2]["statement"]="Changed assertion"
        r=next(x for x in run(req)["reference_ledger"] if x["claim_id"]=="c")
        self.assertEqual(r["binding_change"],"exact_binding_unchanged")
        self.assertEqual(r["review_state"],"requires_rereview")
    def test_bad_or_duplicate_prior_review_refusal(self):
        req=fixture();req["reviews"][0]["claim_sha256"]="0"*64;self.assertEqual(run(req,2)["error"],"stale_baseline_review")
        req=fixture();req["reviews"].append(copy.deepcopy(req["reviews"][0]));self.assertEqual(run(req,2)["error"],"duplicate_review")
        req=fixture();req["reviews"][0]["reference_index"]=1;self.assertEqual(run(req,2)["error"],"stale_baseline_review")
    def test_invalid_receipt_and_no_auto_repair(self):
        req=fixture();req["new"]["evidence"][1]["receipt_json"]+="x"
        got=run(req);r=next(x for x in got["reference_ledger"] if x["claim_id"]=="b")
        self.assertEqual(r["current_link_status"],"invalid_evidence")
        self.assertEqual(r["review_state"],"requires_rereview")
        self.assertIsNone(got["underlying_manual"]["repair"])
    def test_relabel_multiple_candidates_no_inference(self):
        req=fixture();new=copy.deepcopy(req["new"]["evidence"][1]);new["id"]="contrast-other";req["new"]["evidence"].append(new)
        got=run(req);rel=next(x for x in got["evidence_ledger"] if x["evidence_id"]=="contrast")
        self.assertEqual(rel["identical_relabel_candidates"],["contrast-new","contrast-other"])
        self.assertIsNone(rel["chosen_replacement"])
    def test_exact_claim_digest_and_html_links(self):
        req=fixture();req["new"]["claims"][2]["statement"]="<script>untrusted</script>"
        got=run(req);html=got["review_manual"]["html"]
        self.assertNotIn("<script>",html);self.assertIn("&lt;script&gt;",html)
        self.assertEqual(got["review_manual"]["counts"]["broken"],0)
        c=next(x for x in got["claims"] if x["claim_id"]=="c")
        self.assertEqual(c["current_claim_sha256"],digest(req["new"]["claims"][2]))
    def test_determinism_and_bound(self):
        req=fixture();self.assertEqual(run(req),run(copy.deepcopy(req)))
        req["reviews"]*=41;self.assertEqual(run(req,2)["error"],"review_limit")
    def test_dependent_other_reference_needs_re_review(self):
        req=fixture();oldc=req["old"]["claims"][0];newc=req["new"]["claims"][0]
        r=copy.deepcopy(req["old"]["claims"][2]["references"][0]);oldc["references"].append(r);newc["references"].append(copy.deepcopy(r))
        req["reviews"][0]=review(oldc);req["reviews"].append(review(oldc,1))
        got=run(req);rr=[x for x in got["reference_ledger"] if x["claim_id"]=="a"]
        self.assertEqual(rr[1]["binding_change"],"exact_binding_unchanged")
        self.assertEqual(rr[1]["review_state"],"requires_rereview")
        self.assertIn("claim_digest_changed",rr[1]["reasons"])
    def test_byte_only_vs_projection_change(self):
        req=fixture();got=run(req);e=next(x for x in got["evidence_ledger"] if x["evidence_id"]=="paired")
        self.assertFalse(e["projection_changed"])
        e2=req["new"]["evidence"][0];receipt=json.loads(e2["receipt_json"])
        receipt["unit"]="cm";e2["receipt_json"]=json.dumps(receipt);e2["sha256"]=sha(e2["receipt_json"].encode())
        req["new"]["claims"][0]["references"][0]["sha256"]=e2["sha256"]
        got=run(req);e=next(x for x in got["evidence_ledger"] if x["evidence_id"]=="paired")
        self.assertTrue(e["projection_changed"])
    def test_review_for_invalid_baseline_refused(self):
        req=fixture();req["old"]["evidence"][0]["receipt_json"]+="x"
        self.assertEqual(run(req,2)["error"],"stale_baseline_review")
    def test_pin_tamper(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for n in ("review_staleness.py","audit_manual.py","manual_pinned.py","migration_pinned.py","reference_repair.py"):shutil.copyfile(HERE/n,p/n)
            f=p/"audit_manual.py";f.write_bytes(f.read_bytes()+b"\n#tamper")
            cp=subprocess.run([sys.executable,"-B",str(p/"review_staleness.py")],input=json.dumps(fixture()).encode(),capture_output=True)
            self.assertEqual(cp.returncode,2);self.assertEqual(json.loads(cp.stdout)["error"],"pinned_source_mismatch")
if __name__=="__main__":unittest.main(verbosity=2)
