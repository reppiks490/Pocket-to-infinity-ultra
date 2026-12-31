import copy,hashlib,json,pathlib,subprocess,sys,unittest
from html.parser import HTMLParser
HERE=pathlib.Path(__file__).parent
CLI=HERE/"audit_manual.py"
def entry(id,kind,filename,commit):
    text=(HERE/filename).read_text(encoding="utf-8")
    return {"id":id,"type":kind,"source_commit":commit,"receipt_json":text,"sha256":hashlib.sha256(text.encode()).hexdigest()}
def claim(id,text,targets):
    return {"id":id,"statement":text,"references":[{"evidence_id":item["id"],"type":item["type"],"sha256":item["sha256"]} for item in targets]}
def fixture(apply=False):
    p=entry("paired-old","aq04-paired","aq04-example.json","b425042e931c968d49aea9682ef9b90fe5490b5d")
    c=entry("contrast","aq08-contrast","aq08-example.json","269f98f5df85e0572abfdf2dc22c5477941b75ef")
    d=entry("dossier","aq01-revision","aq01-example.json","bb022d24b3bb1eccf4b39a7ec82547446bf6cc64")
    claims=[claim("lab","Synthetic lab: paired support and declared contrast",[p,c]),claim("research","Synthetic research declaration revision",[d])]
    old={"title":"Synthetic lab documentation","evidence":[p,c,d],"claims":claims}
    new=copy.deepcopy(old)
    new["evidence"][0]["id"]="paired-new"
    return {"schema":"AQ12-V3-A-audit-manual-1","old":old,"new":new,"apply":apply,"mappings":[{"from":"paired-old","to":"paired-new"}] if apply else []}
def run(req,code=0):
    proc=subprocess.run([sys.executable,"-B",str(CLI)],input=json.dumps(req,sort_keys=True).encode(),capture_output=True)
    if proc.returncode!=code: raise AssertionError((proc.returncode,proc.stdout[:1200],proc.stderr))
    return json.loads(proc.stdout)
class Links(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.targets=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.add(a["id"])
        if tag=="a" and a.get("href","").startswith("#"):self.targets.append(a["href"][1:])
class TestAudit(unittest.TestCase):
    def test_exact_pinned_projection_and_removed_ref(self):
        got=run(fixture()); self.assertEqual(got["old"]["compiled"]["counts"]["broken"],0)
        self.assertEqual(got["new_before_repair"]["compiled"]["counts"]["broken"],1)
        vals={e["id"]:e for e in got["new_before_repair"]["evidence"]}
        self.assertEqual(vals["paired-new"]["projection"]["common_seconds"],31)
        self.assertEqual(vals["paired-new"]["projection"]["common_mean_difference"],"-109/62")
        self.assertEqual(vals["contrast"]["projection"]["variance_exact"],"3")
        self.assertEqual(vals["contrast"]["projection"]["margin_vs_threshold"],"below")
        self.assertEqual(vals["dossier"]["projection"]["changed_claims"],1)
        self.assertEqual(vals["dossier"]["projection"]["withdrawn_claims"],1)
        self.assertEqual(vals["dossier"]["projection"]["introduced_claims"],1)
        self.assertEqual(got["new_before_repair"]["references"][0]["status"],"missing_evidence")
        self.assertIn("e-paired-old",got["new_before_repair"]["compiled"]["text"])
    def test_optin_identical_relocation(self):
        got=run(fixture(True))
        self.assertEqual(got["new_after_repair"]["compiled"]["counts"]["broken"],0)
        self.assertEqual(got["repair"]["repaired"],[{"source":"c-lab","block_index":1,"from":"e-paired-old","to":"e-paired-new"}])
        refs=got["new_after_repair"]["references"]
        self.assertEqual(refs[0]["effective_id"],"paired-new")
        self.assertEqual(refs[0]["status"],"relocated_exact_receipt")
        self.assertFalse(got["repair"]["active_redirect_created"])
        self.assertEqual(got["new_before_repair"]["compiled"]["counts"]["broken"],1)
    def test_bad_digest_marks_invalid_not_linked(self):
        req=fixture();req["new"]["evidence"][1]["sha256"]="0"*64
        got=run(req)["new_before_repair"]
        self.assertEqual(got["evidence"][1]["status"],"invalid")
        self.assertEqual(got["evidence"][1]["reason"],"receipt_digest_mismatch")
        self.assertEqual(got["references"][1]["status"],"invalid_evidence")
        self.assertEqual(got["compiled"]["counts"]["broken"],2)
    def test_rehashed_arithmetic_lies_rejected(self):
        for idx,key,value in [(0,"common_seconds",32),(1,"variance_exact","5/1")]:
            req=fixture();e=req["new"]["evidence"][idx];r=json.loads(e["receipt_json"])
            if idx==0:r["summary"][key]=value
            else:r[key]=value
            e["receipt_json"]=json.dumps(r);e["sha256"]=hashlib.sha256(e["receipt_json"].encode()).hexdigest()
            got=run(req)["new_before_repair"]["evidence"][idx]
            self.assertEqual(got["status"],"invalid");self.assertEqual(got["reason"],"receipt_contract")
    def test_source_commit_mismatch(self):
        req=fixture();req["new"]["evidence"][2]["source_commit"]="f"*40
        self.assertEqual(run(req)["new_before_repair"]["evidence"][2]["reason"],"producer_commit_mismatch")
    def test_wrong_expected_digest_not_repaired(self):
        req=fixture(True);req["new"]["claims"][0]["references"][0]["sha256"]="f"*64
        got=run(req)
        self.assertEqual(got["repair"]["repaired"],[])
        self.assertEqual(got["new_after_repair"]["compiled"]["counts"]["broken"],1)
        self.assertEqual(got["new_after_repair"]["references"][0]["status"],"removed_identity_mismatch")
    def test_repair_rejects_nonidentical_target(self):
        req=fixture(True);req["mappings"][0]["to"]="contrast"
        self.assertEqual(run(req,2)["error"],"mapping_receipt_identity")
        req=fixture();req["mappings"]=[{"from":"paired-old","to":"paired-new"}]
        self.assertEqual(run(req,2)["error"],"repair_not_opted_in")
    def test_html_escape_and_anchor_oracle(self):
        req=fixture(True);req["new"]["claims"][0]["statement"]="<script>alert(1)</script>"
        got=run(req)
        html=got["new_after_repair"]["compiled"]["html"];self.assertNotIn("<script>",html);self.assertIn("&lt;script&gt;",html)
        p=Links();p.feed(html);self.assertTrue(set(p.targets)<=p.ids)
        self.assertEqual(len([a for a in p.targets if a=="s-e-paired-new"]),2)
    def test_dossier_reference_index_tamper(self):
        req=fixture();e=req["new"]["evidence"][2];r=json.loads(e["receipt_json"])
        r["changes"][0]["references"][0]["after"]["candidate_indices"]=[999]
        e["receipt_json"]=json.dumps(r);e["sha256"]=hashlib.sha256(e["receipt_json"].encode()).hexdigest()
        self.assertEqual(run(req)["new_before_repair"]["evidence"][2]["reason"],"receipt_contract")
    def test_duplicate_ids_bounded_claims(self):
        req=fixture();req["new"]["evidence"].append(copy.deepcopy(req["new"]["evidence"][1]));self.assertEqual(run(req,2)["error"],"duplicate_evidence_id")
        req=fixture();req["new"]["claims"]=[{"id":"q-"+str(i),"statement":"x","references":[]} for i in range(21)];self.assertEqual(run(req,2)["error"],"claim_limit")
        req=fixture();req["new"]["claims"][0]["references"]*=5;self.assertEqual(run(req,2)["error"],"reference_limit")
    def test_determinism_and_no_automatic_repair(self):
        req=fixture();a=run(req);b=run(copy.deepcopy(req));self.assertEqual(a,b)
        self.assertEqual(a["new_before_repair"],a["new_after_repair"])
        self.assertIsNone(a["repair"])
    def test_count_conservation_and_pin_tamper(self):
        import tempfile,shutil
        req=fixture(True);got=run(req)
        for key in ("old","new_before_repair","new_after_repair"):
            x=got[key];refs=x["references"];self.assertEqual(x["compiled"]["counts"]["resolved"],sum(r["status"] in ("linked_exact_receipt","relocated_exact_receipt") for r in refs))
            self.assertEqual(x["compiled"]["counts"]["broken"],len(refs)-x["compiled"]["counts"]["resolved"])
        with tempfile.TemporaryDirectory() as t:
            dst=pathlib.Path(t)
            for n in ("audit_manual.py","manual_pinned.py","migration_pinned.py","reference_repair.py"):shutil.copyfile(HERE/n,dst/n)
            p=dst/"manual_pinned.py";p.write_bytes(p.read_bytes()+b"\n#tampered")
            proc=subprocess.run([sys.executable,"-B",str(dst/"audit_manual.py")],input=json.dumps(req).encode(),capture_output=True)
            self.assertEqual(proc.returncode,2);self.assertEqual(json.loads(proc.stdout)["error"],"pinned_source_mismatch")
    def test_rehashed_dossier_record_declaration_tamper(self):
        req=fixture();e=req["new"]["evidence"][2];r=json.loads(e["receipt_json"])
        r["editions"]["after"]["records"][0]["title"]="altered without updating record digest"
        e["receipt_json"]=json.dumps(r);e["sha256"]=hashlib.sha256(e["receipt_json"].encode()).hexdigest()
        self.assertEqual(run(req)["new_before_repair"]["evidence"][2]["reason"],"receipt_contract")
    def test_rehashed_incompatible_dimensions(self):
        req=fixture();e=req["new"]["evidence"][1];r=json.loads(e["receipt_json"]);r["unit"]="kg"
        e["receipt_json"]=json.dumps(r);e["sha256"]=hashlib.sha256(e["receipt_json"].encode()).hexdigest()
        self.assertEqual(run(req)["new_before_repair"]["evidence"][1]["reason"],"receipt_contract")
    def test_rehashed_duplicate_time_bin(self):
        req=fixture();e=req["new"]["evidence"][0];r=json.loads(e["receipt_json"])
        r["bins"][1]["start"]=r["bins"][0]["start"];r["bins"][1]["end"]=r["bins"][0]["end"]
        e["receipt_json"]=json.dumps(r);e["sha256"]=hashlib.sha256(e["receipt_json"].encode()).hexdigest()
        self.assertEqual(run(req)["new_before_repair"]["evidence"][0]["reason"],"receipt_contract")
if __name__=="__main__":unittest.main(verbosity=2)
