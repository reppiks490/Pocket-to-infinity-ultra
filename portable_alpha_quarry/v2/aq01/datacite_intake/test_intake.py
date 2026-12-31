import json,sys,subprocess,pathlib,unittest,copy,hashlib
if "SOURCE" not in globals():
    p=pathlib.Path(__file__).parent;SOURCE=(p/"intake.py").read_text();DEPS={k:(p/k).read_text() for k in ("bridge.py","datacite_receipt.py","normalize_doi.py","dossier.py")}
def cli(a=None,raw=None,deps=DEPS):
    cmd="DEPS="+repr(deps)+"\n"+SOURCE
    r=subprocess.run([sys.executable,"-I","-B","-c",cmd],input=raw if raw is not None else json.dumps(a).encode(),capture_output=True,timeout=8)
    return r.returncode,json.loads(r.stdout)
def upstream(name,req):
    r=subprocess.run([sys.executable,"-I","-B","-c",DEPS[name]],input=json.dumps(req).encode(),capture_output=True,timeout=5)
    return r.returncode,json.loads(r.stdout)
def receipt(doi="10.9999/Synthetic",stamp="2026-01-03T00:00:00Z"):
    return {"expected_doi":doi,"request_url":"https://api.datacite.org/dois/"+doi.lower(),"retrieved_at":stamp,"http_status":200,"content_type":"application/vnd.api+json","response":{"data":{"id":doi,"type":"dois","attributes":{"doi":doi,"types":{"resourceTypeGeneral":"Dataset"},"metadataVersion":2,"state":"findable","created":"2026-01-01T00:00:00Z","updated":"2026-01-02T00:00:00Z"}}}}
def reference(d):return {"scheme":"doi","value":d}
def request(rs=None,records=None,refs=None):
    return {"receipts":rs if rs is not None else [receipt()],"records":records if records is not None else [],"claims":[{"id":"c1","statement":"Synthetic claim","references":refs if refs is not None else [reference("doi:10.9999/SYNTHETIC")]}]}
class Test(unittest.TestCase):
    def test_projection(self):
        a=request();rc,o=cli(a);self.assertEqual(rc,0)
        rc,p=upstream("datacite_receipt.py",a["receipts"][0]);self.assertEqual(rc,0)
        mapped={"identity":reference("10.9999/synthetic"),"title":None,"source":{"locator":"https://api.datacite.org/dois/10.9999/synthetic","observed_at":"2026-01-03T00:00:00Z"},"rights":{"status":"unknown","statement":None}}
        direct={"records":[mapped],"claims":[{"id":"c1","statement":"Synthetic claim","references":[reference("10.9999/synthetic")]}]}
        self.assertEqual(upstream("dossier.py",direct),(0,o["dossier"]))
        self.assertEqual(o["intake_receipts"][0]["validated_receipt"],p)
        self.assertEqual(o["dossier"]["report"]["status"],"review_required")
        r=o["dossier"]["report"]["records"][0];self.assertIsNone(r["title"]);self.assertEqual(r["rights"]["declared_status"],"unknown")
        self.assertFalse(p["transport_authenticated"]);self.assertFalse(p["doi_existence_verified"]);self.assertEqual(r["source"]["observed_at"],"2026-01-03T00:00:00Z")
    def test_precision(self):
        rc,o=cli(request([receipt(stamp="2026-01-03T00:00:00.000001Z")]))
        self.assertEqual(rc,0);r=o["intake_receipts"][0];self.assertEqual(r["observed_at_mapping"],"fractional_second_unrepresentable")
        self.assertEqual(r["validated_receipt"]["retrieved_at"],"2026-01-03T00:00:00.000001Z");self.assertIsNone(o["dossier"]["report"]["records"][0]["source"]["observed_at"])
    def test_same_vs_different(self):
        a=request([receipt(),receipt("10.9999/Other"),receipt()],refs=[reference("https://doi.org/10.9999/synthetic"),reference("doi:10.9999/OTHER"),reference("10.9999/missing")])
        rc,o=cli(a);self.assertEqual(rc,0)
        refs=o["dossier"]["report"]["claims"][0]["references"]
        self.assertEqual([(x["status"],x["candidate_record_indices"]) for x in refs],[("ambiguous",[0,2]),("linked",[1]),("missing",[])])
        self.assertEqual([x["record_index"] for x in o["intake_receipts"]],[0,1,2])
    def test_existing(self):
        user={"identity":reference("10.9999/synthetic"),"title":"Caller title","source":{"locator":None,"observed_at":None},"rights":{"status":"open_license","statement":"Caller declaration only"}}
        rc,o=cli(request(records=[user]));self.assertEqual(rc,0)
        r=o["dossier"]["report"]["records"];self.assertEqual(r[0]["rights"]["declared_status"],"open_license");self.assertEqual(r[1]["rights"]["declared_status"],"unknown")
        self.assertEqual(o["intake_receipts"][0]["record_index"],1);self.assertEqual(o["dossier"]["report"]["claims"][0]["references"][0]["status"],"ambiguous")
    def test_receipt_refusal(self):
        for field,v in [("http_status",404),("request_url","https://example.org"),("retrieved_at","2025-01-01T00:00:00Z")]:
            r=receipt();r[field]=v;rc,o=cli(request([r]));self.assertEqual(rc,2);self.assertEqual(o["error"],"receipt_refused");self.assertEqual(o["receipt_index"],0)
        for field,v in [("doi","10.9999/wrong"),("state","draft"),("title","unsolicited")]:
            r=receipt();r["response"]["data"]["attributes"][field]=v;self.assertEqual(cli(request([r]))[1]["error"],"receipt_refused")
        # DataCite subset accepts a 201-character suffix; original dossier refuses it.
        self.assertEqual(cli(request([receipt("10.9999/"+"a"*201)]))[1],{"error":"dossier_doi_subset","receipt_index":0})
    def test_limits_and_pin(self):
        for a in [request([]),request([receipt()]*17),request(records=[{}]*256),{"receipts":[receipt()],"records":[],"claims":[],"extra":1}]:
            self.assertEqual(cli(a)[0],2)
        self.assertEqual(cli(raw=b'{"receipts":[],"receipts":[]}'),(2,{"error":"invalid_request"}))
        for k in DEPS:
            deps=dict(DEPS);deps[k]+="\n# tamper";self.assertEqual(cli(request(),deps=deps),(2,{"error":"dependency_pin"}))
    def test_deterministic(self):self.assertEqual(cli(request()),cli(request()))
if __name__=="__main__":unittest.main()
