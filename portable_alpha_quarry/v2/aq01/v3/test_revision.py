"""AQ01 V3: fixed revision CLI tests; see README."""
import copy, hashlib, json, pathlib, subprocess, sys, unittest
def cli(req):
    raw=json.dumps(req,ensure_ascii=True).encode()
    return execute(raw)
def execute(raw):
    p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("revision.py"))],input=raw,capture_output=True,check=False)
    return p.returncode,json.loads(p.stdout)
def ident(v):return {"scheme":"doi" if v.startswith("10.") else "local","value":v}
def record(v,title=None):
    return {"identity":ident(v) if v else None,"title":title,"source":{"locator":None,"observed_at":None},"rights":{"status":"unknown","statement":None}}
def claim(i,refs,s="Synthetic statement"):
    return {"id":i,"statement":s,"references":[ident(v) for v in refs]}
def fixture():
    return {"before":{"records":[record("10.1234/A","old"),record("x"),record("x")],"claims":[claim("C",["10.1234/A","x","gone","gone"]),claim("D",["x"])]},"after":{"records":[record("x"),record("10.1234/a","new"),record("new")],"claims":[claim("C",["10.1234/a","x","new"],"Revised"),claim("E",["missing"])]}}
def row(x,id):
    return next(r for r in x["changes"] if r["claim_id"]==id)
def ref(x,key):
    return next(r for r in x["references"] if r["identity"]["value"]==key)
class Test(unittest.TestCase):
    def result(self,q):
        code,out=cli(q)
        self.assertEqual(code,0)
        return out
    def test_revision(self):
        out=self.result(fixture())
        self.assertEqual([r["claim_id"] for r in out["changes"]],["C","D","E"])
        c=row(out,"C")
        self.assertEqual(c["statement_status"],"changed")
        self.assertEqual((ref(c,"10.1234/a")["before"]["status"],ref(c,"10.1234/a")["after"]["status"]),("linked","linked"))
        self.assertNotEqual(ref(c,"10.1234/a")["before"]["candidate_hashes"],ref(c,"10.1234/a")["after"]["candidate_hashes"])
        self.assertEqual((ref(c,"x")["before"]["status"],ref(c,"x")["after"]["status"]),("ambiguous","linked"))
        self.assertEqual(ref(c,"gone")["before"]["occurrences"],2)
        self.assertIsNone(ref(c,"gone")["after"])
        self.assertIsNone(ref(c,"new")["before"])
        self.assertEqual(row(out,"D")["statement_status"],"withdrawn")
        self.assertEqual(row(out,"E")["statement_status"],"introduced")
        self.assertEqual(out["manual"]["counts"]["broken"],0)
        self.assertIn("no factual support",out["disclaimer"].lower())
    def test_reorder_and_case(self):
        q=fixture();q["after"]=copy.deepcopy(q["before"]);q["after"]["records"].reverse()
        q["after"]["claims"].reverse()
        q["after"]["claims"][1]["references"][0]["value"]="10.1234/a"
        out=self.result(q)
        self.assertTrue(all(r["statement_status"]=="unchanged" for r in out["changes"]))
        for c in out["changes"]:
            for r in c["references"]:
                a,b=r["before"],r["after"]
                self.assertEqual((a["status"],a["candidate_hashes"],a["occurrences"]),(b["status"],b["candidate_hashes"],b["occurrences"]))
    def test_exact_oracle(self):
        # Ground truth direct synthetic data, exact DOI canonicalization and declared metadata fingerprint.
        q=fixture();out=self.result(q)
        digest=lambda r: hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
        for side in ("before","after"):
            edition=q[side]
            for c in edition["claims"]:
                actual=row(out,c["id"])
                for r in c["references"]:
                    k=(r["scheme"],r["value"].lower() if r["scheme"]=="doi" else r["value"])
                    candidates=[]
                    for i,item in enumerate(edition["records"]):
                        if not item["identity"]:continue
                        v=item["identity"];kk=(v["scheme"],v["value"].lower() if v["scheme"]=="doi" else v["value"])
                        if kk==k:
                            canonical=copy.deepcopy(item);canonical["identity"]["value"]=kk[1]
                            candidates.append((i,digest(canonical)))
                    rr=ref(actual,k[1])[side]
                    self.assertEqual(rr["candidate_indices"],[x[0] for x in candidates])
                    self.assertEqual(rr["candidate_hashes"],sorted(x[1] for x in candidates))
                    self.assertEqual(rr["status"],["missing","linked","ambiguous"][min(2,len(candidates))])
    def test_unknown_and_withheld(self):
        q={"before":{"claims":[claim("C",["x"])],"records":[record("x"),record(None)]},"after":{"claims":[claim("C",["x"])],"records":[record(None)]}}
        o=self.result(q)
        self.assertEqual(ref(row(o,"C"),"x")["after"]["status"],"missing")
        self.assertEqual(o["editions"]["after"]["unidentified_record_indices"],[0])
        self.assertIn("unknown_rights",o["editions"]["before"]["records"][0]["flags"])
    def test_escaped_manual(self):
        q=fixture();q["after"]["claims"][0]["statement"]="<script>alert(1)</script>\u2028"
        o=self.result(q);self.assertNotIn("<script>",o["manual"]["html"]);self.assertIn("&lt;script&gt;",o["manual"]["html"])
    def test_refusal(self):
        for q in ({}, {"before":fixture()["before"],"after":None}, {"before":fixture()["before"],"after":{"records":[],"claims":[claim("x",[]),claim("x",[])]}}, {"before":fixture()["before"],"after":{"records":[],"claims":[claim("x",["x"]*65)]}}):
            self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
        self.assertEqual(execute(b'{"before":{},"before":{},"after":{}}'),(2,{"error":"invalid_request"}))
    def test_manual_bound(self):
        q=fixture();q["before"]["claims"]=[claim("C"+str(i),[]) for i in range(60)];q["after"]["claims"]=[claim("D"+str(i),[]) for i in range(59)]
        out=self.result(q);self.assertEqual(len(out["changes"]),119);self.assertEqual(out["manual"]["counts"]["sections"],120)
        q["after"]["claims"].append(claim("D59",[]));self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
    def test_seeded_oracle(self):
        import random
        rng=random.Random(41031)
        names=["x","X","10.1234/A","10.1234/a","y"]
        def canon(v):
            i=ident(v)
            if i["scheme"]=="doi":i["value"]=i["value"].lower()
            return (i["scheme"],i["value"])
        for _ in range(20):
            editions={}
            for side in ("before","after"):
                editions[side]={"records":[record(rng.choice(names),rng.choice([None,"v1","v2"])) for i in range(rng.randrange(8))],
                                "claims":[claim("c",[rng.choice(names) for i in range(rng.randrange(10))])]}
            out=self.result(editions)
            got=row(out,"c")["references"]
            union={canon(r["value"]) for side in editions for r in editions[side]["claims"][0]["references"]}
            self.assertEqual({(r["identity"]["scheme"],r["identity"]["value"]) for r in got},union)
            for r in got:
                k=(r["identity"]["scheme"],r["identity"]["value"])
                for side,e in editions.items():
                    idx=[i for i,v in enumerate(e["records"]) if canon(v["identity"]["value"])==k]
                    count=sum(canon(v["value"])==k for v in e["claims"][0]["references"])
                    if not count:self.assertIsNone(r[side]);continue
                    self.assertEqual(r[side]["occurrences"],count)
                    self.assertEqual(r[side]["candidate_indices"],idx)
                    self.assertEqual(r[side]["status"],("missing","linked","ambiguous")[min(len(idx),2)])
if __name__=="__main__":unittest.main()
