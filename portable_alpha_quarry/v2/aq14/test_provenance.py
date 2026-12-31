import copy,json,pathlib,subprocess,sys,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("provenance.py").read_text()
URL="https://api.crossref.org/works?filter=doi%3A10.5555%2Fsynthetic&rows=1&select=DOI%2Ctype%2Ccreated%2Cdeposited%2Cindexed"
def fixture():
    return {"expected_doi":"10.5555/Synthetic","retrieved_at":"2024-02-29T12:00:00Z","request_url":URL,"http_status":200,"content_type":"application/vnd.crossref-api-message+json","response":{"status":"ok","message-type":"work-list","message":{"total-results":1,"items":[{"DOI":"10.5555/synthetic","type":"journal-article","created":{"date-time":"2024-02-29T00:00:00Z","timestamp":1709164800000,"date-parts":[[2024,2,29]]},"indexed":{"date-time":"2024-02-29T11:59:59.123Z"}}]}}}
def cli(req):
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=req if isinstance(req,bytes) else json.dumps(req).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    return p.returncode,json.loads(p.stdout)
def item(r):return r["response"]["message"]["items"][0]
class TestProvenance(unittest.TestCase):
    def test_synthetic_match(self):
        c,o=cli(fixture());self.assertEqual(c,0);self.assertEqual(o["status"],"contract_match");self.assertEqual(o["doi"],"10.5555/synthetic");self.assertEqual(o["missing_metadata_times"],["deposited"]);self.assertEqual(o["metadata_times"]["indexed"],"2024-02-29T11:59:59.123Z");self.assertEqual(o["provenance"],"caller_receipt_not_transport_authentication")
    def test_optional(self):
        r=fixture();item(r).pop("created");item(r).pop("indexed");c,o=cli(r);self.assertEqual(c,0);self.assertEqual(o["missing_metadata_times"],["created","deposited","indexed"])
    def test_identity(self):
        for v,e in [("10.5555/other","doi_mismatch"),("https://doi.org/10.5555/synthetic","doi_subset"),("10.5555/syn,other","doi_subset")]:
            r=fixture();item(r)["DOI"]=v;self.assertEqual(cli(r),(2,{"error":e}))
    def test_envelope(self):
        for k,v,e in [("request_url","http://example.invalid/","source_url"),("http_status",404,"http_status"),("content_type","text/html","content_type"),("retrieved_at","2024-02-30T12:00:00Z","timestamp")]:
            r=fixture();r[k]=v;self.assertEqual(cli(r),(2,{"error":e}))
        for n in [0,2,True]:
            r=fixture();r["response"]["message"]["total-results"]=n;self.assertEqual(cli(r),(2,{"error":"cardinality"}))
        r=fixture();r["response"]["message"]["items"]*=2;self.assertEqual(cli(r),(2,{"error":"cardinality"}))
        r=fixture();r["response"]["message-type"]="work";self.assertEqual(cli(r),(2,{"error":"response_envelope"}))
    def test_minimization(self):
        for k in ("abstract","author","link","license","title"):
            r=fixture();item(r)[k]="SYNTHETIC-SENTINEL";c,o=cli(r);self.assertEqual((c,o),(2,{"error":"field_minimization"}));self.assertNotIn("SYNTHETIC",json.dumps(o))
    def test_temporal(self):
        for k,v,e in [("date-time","2024-02-29T12:00:01Z","future_metadata_timestamp"),("timestamp",1709164800001,"timestamp_mismatch"),("date-parts",[[2024,2,28]],"timestamp_mismatch"),("date-time","2024-02-30T00:00:00Z","timestamp")]:
            r=fixture();item(r)["created"][k]=v;self.assertEqual(cli(r),(2,{"error":e}))
        r=fixture();item(r)["indexed"]["date-time"]="2024-02-29T12:00:00Z";self.assertEqual(cli(r)[0],0)
    def test_malformed(self):
        for raw in [b'{"response":{},"response":{}}',b'{"x":NaN}',b' '*65537,b'\xff']:
            self.assertEqual(cli(raw)[0],2)
if __name__=="__main__":unittest.main()
