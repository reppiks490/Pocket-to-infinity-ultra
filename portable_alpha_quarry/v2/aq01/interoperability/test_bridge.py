import json,pathlib,subprocess,sys,unittest
if "BRIDGE" not in globals():
 P=pathlib.Path(__file__).resolve().parent
 BRIDGE=(P/"bridge.py").read_text()
 NORMALIZER=(P/"normalize_doi.py").read_bytes()
 DOSSIER=(P/"dossier.py").read_bytes()
def cli(code,req):
    p=subprocess.run([sys.executable,"-I","-B","-c",code],input=req if isinstance(req,bytes) else json.dumps(req).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    return p.returncode,json.loads(p.stdout)
def call(req,deps=(NORMALIZER,DOSSIER)):
    code="__name__='bridge_test'\n"+BRIDGE+"\nraise SystemExit(main("+repr(deps)+"))"
    return cli(code,req)
def doi(x):return {"scheme":"doi","value":x}
def local(x):return {"scheme":"local","value":x}
def rec(k):return {"identity":k,"title":"Synthetic source","source":{"locator":"sample","observed_at":"2026-01-01T00:00:00Z"},"rights":{"status":"unknown","statement":None}}
def claim(name,refs):return {"id":name,"statement":"Synthetic proposition","references":refs}
def req(records,refs):return {"records":[rec(k) for k in records],"claims":[claim("c",refs)]}
class TestBridge(unittest.TestCase):
    def test_actual_entrypoint_parity(self):
        forms=["10.5555/Foo","doi:10.5555/foo","https://doi.org/10.5555/%46oo","http://dx.doi.org/10.5555/FOO","doi.org/10.5555/f%6Fo","10.5555/bar","https://doi.org/10.5555/bar%2Fx"]
        c,expected=cli(NORMALIZER.decode(),forms);self.assertEqual(c,0);self.assertTrue(all(x["supported"] for x in expected))
        direct=req([doi(expected[0]["doi"]),doi(expected[5]["doi"])],[doi(x["doi"]) for x in expected])
        c,dossier=cli(DOSSIER.decode(),direct);self.assertEqual(c,0)
        c,output=call(req([doi(forms[0]),doi(forms[5])],[doi(x) for x in forms]));self.assertEqual(c,0);self.assertEqual(output["dossier"],dossier)
        refs=dossier["report"]["claims"][0]["references"];self.assertEqual([q["status"] for q in refs],["linked"]*6+["missing"]);self.assertEqual(refs[1]["duplicate_of"],0);self.assertEqual(dossier["report"]["claims"][0]["distinct_linked_count"],2)
    def test_duplicate_catalog(self):
        c,o=call(req([doi("doi:10.5555/Test"),doi("https://doi.org/10.5555/%74est")],[doi("10.5555/test")]))
        self.assertEqual(c,0);r=o["dossier"]["report"]["claims"][0]["references"][0];self.assertEqual(r["status"],"ambiguous");self.assertEqual(r["candidate_record_indices"],[0,1])
    def test_normalizer_refusals(self):
        for v in ["https://doi.org/10.5555/a?query=x","https://doi.org/10.5555/a%ZZ","https://evil.invalid/10.5555/a","doi:10.5555/%61","https://doi.org/10.5555/%FF","10.5555/a/../b"]:
            with self.subTest(v=v):
                self.assertFalse(cli(NORMALIZER.decode(),v)[1]["supported"])
                self.assertEqual(call(req([], [doi(v)])),(2,{"error":"doi_normalization_refused","location":{"claim_index":0,"reference_index":0}}))
    def test_strict_dossier_subset(self):
        for v in ["https://doi.org/10.5555/a%252Fb","https://doi.org/10.5555/a%3Fb","10.5555/a:b","10.5555/雪","10.1/a","10.5555/"+"a"*201]:
            with self.subTest(v=v):
                c,n=cli(NORMALIZER.decode(),v);self.assertEqual(c,0);self.assertTrue(n["supported"])
                self.assertEqual(call(req([doi(v)],[])),(2,{"error":"dossier_doi_subset","location":{"record_index":0}}))
    def test_local_unknown_unchanged(self):
        x=req([None,local("R"),local("r")],[local("R")]);c,d=cli(DOSSIER.decode(),x);self.assertEqual(c,0);c,b=call(x);self.assertEqual(c,0);self.assertEqual(b["dossier"],d);self.assertEqual(b["normalization_receipt"]["occurrences"],[])
    def test_identity_forms_bound(self):
        # 200-character suffix retained at dossier limit; case fold only.
        v="10.5555/"+"x"*200;c,o=call(req([doi("doi:"+v.upper())],[doi(v)]));self.assertEqual(c,0);self.assertEqual(o["dossier"]["report"]["claims"][0]["distinct_linked_count"],1)
        self.assertEqual(call(req([], [doi(v)]*65)),(2,{"error":"invalid_request"}))
        self.assertEqual(call(b'{"claims":[],"claims":[]}'),(2,{"error":"invalid_request"}))
    def test_pin_refusal(self):
        x=req([],[])
        for deps in [(NORMALIZER+b"\n",DOSSIER),(NORMALIZER,DOSSIER+b"\n")]:
            self.assertEqual(call(x,deps),(2,{"error":"dependency_pin"}))
if __name__=="__main__":unittest.main()
