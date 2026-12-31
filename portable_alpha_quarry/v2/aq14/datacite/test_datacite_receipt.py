import copy,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
IN_MEMORY="SOURCE" in globals()
if not IN_MEMORY:SOURCE=(HERE/"datacite_receipt.py").read_text()
def run(req):
    raw=req if isinstance(req,bytes) else json.dumps(req).encode()
    cmd=[sys.executable,"-I","-B"]+(["-c",SOURCE] if IN_MEMORY else [str(HERE/"datacite_receipt.py")])
    p=subprocess.run(cmd,input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    assert not p.stderr,p.stderr
    return p.returncode,json.loads(p.stdout)
def fixture():
    return {"expected_doi":"10.99999/AQ14-SYNTHETIC","request_url":"https://api.datacite.org/dois/10.99999/aq14-synthetic",
            "retrieved_at":"2026-01-04T00:00:00Z","http_status":200,"content_type":"application/vnd.api+json",
            "response":{"data":{"id":"10.99999/aq14-synthetic","type":"dois","attributes":{
                "doi":"10.99999/AQ14-SYNTHETIC","types":{"resourceTypeGeneral":"Dataset"},"metadataVersion":3,
                "state":"findable","created":"2026-01-01T00:00:00Z","registered":"2026-01-02T00:00:00.123Z",
                "updated":"2026-01-03T00:00:00Z"}}}}
class Tests(unittest.TestCase):
    def test_normal(self):
        q=fixture();rc,r=run(q);self.assertEqual(rc,0)
        self.assertEqual((r["doi"],r["metadata_version"],r["registered"]),("10.99999/aq14-synthetic",3,"2026-01-02T00:00:00.123000Z"))
        self.assertEqual(r["linked_dataset_rights"],"unknown")
        self.assertFalse(r["transport_authenticated"]);self.assertFalse(r["doi_existence_verified"]);self.assertFalse(r["historical_availability_verified"])
        self.assertEqual(r["dataset_content_version"],"not_collected")
    def test_optional_and_boundary(self):
        for value in ("missing",None):
            q=fixture();a=q["response"]["data"]["attributes"]
            if value=="missing":a.pop("registered")
            else:a["registered"]=None
            a["created"]=a["updated"]=q["retrieved_at"];a["metadataVersion"]=0
            rc,r=run(q);self.assertEqual(rc,0)
            self.assertIsNone(r["registered"]);self.assertEqual(r["missing_optional_fields"],["registered"])
    def test_source_identity(self):
        for path in ("http://api.datacite.org/dois/10.99999/aq14-synthetic",
                     "https://api.datacite.org.evil/dois/10.99999/aq14-synthetic",
                     "https://api.datacite.org/dois/10.99999/aq14-synthetic?enriched=true",
                     "https://api.datacite.org/dois/10.99999%2Faq14-synthetic",
                     "https://api.datacite.org/dois/10.99999/AQ14-SYNTHETIC"):
            q=fixture();q["request_url"]=path;self.assertEqual(run(q),(2,{"error":"source_url"}))
        for bad in ("10.99999/../x","10.99999/./x"):
            q=fixture();q["expected_doi"]=bad;self.assertEqual(run(q),(2,{"error":"doi_path_segment"}))
        for bad in ("10.99999/a?b","10.99999/a#b","10.99999/a%2Fb","doi:10.99999/a"):
            q=fixture();q["expected_doi"]=bad;self.assertEqual(run(q),(2,{"error":"doi_format"}))
        q=fixture();q["response"]["data"]["id"]="10.99999/other";self.assertEqual(run(q),(2,{"error":"singleton_doi_mismatch"}))
        q=fixture();q["response"]["data"]["attributes"]["doi"]="10.99999/other";self.assertEqual(run(q),(2,{"error":"attribute_doi_mismatch"}))
    def test_http_and_envelope(self):
        for status in (404,406,201,True,"200"):
            q=fixture();q["http_status"]=status;self.assertEqual(run(q),(2,{"error":"http_status"}))
        for media in ("application/json","text/html","application/vnd.api+json; charset=utf-8"):
            q=fixture();q["content_type"]=media;self.assertEqual(run(q),(2,{"error":"content_type"}))
        q=fixture();q["response"]["data"]=[q["response"]["data"]];self.assertEqual(run(q),(2,{"error":"singleton_schema"}))
        q=fixture();q["response"]["data"]["type"]="works";self.assertEqual(run(q),(2,{"error":"resource_type"}))
        q=fixture();q["response"]["meta"]={};self.assertEqual(run(q),(2,{"error":"minimized_response_schema"}))
        q=fixture();q["response"]["data"]["relationships"]={};self.assertEqual(run(q),(2,{"error":"singleton_schema"}))
    def test_field_minimization(self):
        for k in ("creators","descriptions","titles","rightsList","xml","url","version"):
            q=fixture();q["response"]["data"]["attributes"][k]=[];self.assertEqual(run(q),(2,{"error":"minimized_attributes_schema"}))
        for k in ("doi","types","metadataVersion","state","created","updated"):
            q=fixture();q["response"]["data"]["attributes"].pop(k);self.assertEqual(run(q),(2,{"error":"minimized_attributes_schema"}))
        for state in ("draft","registered","unknown"):
            q=fixture();q["response"]["data"]["attributes"]["state"]=state;self.assertEqual(run(q),(2,{"error":"public_findable_state_required"}))
        q=fixture();q["response"]["data"]["attributes"]["types"]["resourceTypeGeneral"]="Text";self.assertEqual(run(q),(2,{"error":"dataset_required"}))
        q=fixture();q["response"]["data"]["attributes"]["types"]["resourceType"]="text";self.assertEqual(run(q),(2,{"error":"minimized_dataset_type"}))
        for v in (True,-1,2.0,"3",2147483648,None):
            q=fixture();q["response"]["data"]["attributes"]["metadataVersion"]=v;self.assertEqual(run(q),(2,{"error":"metadata_version"}))
    def test_time_order(self):
        for field,val,reason in [("created","2026-01-04T00:00:00Z","metadata_chronology"),
                                 ("registered","2025-12-31T00:00:00Z","metadata_chronology"),
                                 ("registered","2026-01-04T00:00:00Z","metadata_chronology"),
                                 ("updated","2026-01-05T00:00:00Z","metadata_after_retrieval"),
                                 ("updated","2026-01-03T00:00:00+00:00","utc_timestamp"),
                                 ("created","2026-02-30T00:00:00Z","utc_timestamp"),
                                 ("updated","2026-01-03T00:00:60Z","utc_timestamp"),
                                 ("updated",None,"utc_timestamp")]:
            q=fixture();q["response"]["data"]["attributes"][field]=val;self.assertEqual(run(q),(2,{"error":reason}))
        q=fixture();q["retrieved_at"]="2026-01-02T00:00:00Z";self.assertEqual(run(q),(2,{"error":"metadata_after_retrieval"}))
    def test_malformed(self):
        for raw,reason in [(b"{","invalid_request"),(b'{"a":1,"a":2}',"duplicate_json_key"),
                           (b'NaN',"nonfinite"),(b" "*65537,"input_limit"),(b"\xff","invalid_request")]:
            self.assertEqual(run(raw),(2,{"error":reason}))
if __name__=="__main__":unittest.main()
