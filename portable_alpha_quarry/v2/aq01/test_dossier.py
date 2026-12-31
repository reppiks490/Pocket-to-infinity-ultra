import json,pathlib,subprocess,sys,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("dossier.py").read_text()
def doi(v):return {"scheme":"doi","value":v}
def local(v):return {"scheme":"local","value":v}
def rec(k,title="Synthetic study",loc="Synthetic source label",at="2026-01-01T00:00:00Z",rights="open_license",statement="Synthetic declaration"):
    return {"identity":k,"title":title,"source":{"locator":loc,"observed_at":at},"rights":{"status":rights,"statement":statement}}
def claim(k,refs,statement="Synthetic proposition"):return {"id":k,"statement":statement,"references":refs}
def req(r,c):return {"records":r,"claims":c}
def cli(r):
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=r if isinstance(r,bytes) else json.dumps(r).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    return p.returncode,json.loads(p.stdout)
class TestDossier(unittest.TestCase):
    def test_link(self):
        r=req([rec(doi("10.5555/Foo"))],[claim("C1",[doi("https://doi.org/10.5555/foo")])])
        code,a=cli(r);self.assertEqual(code,0);o=a["report"];self.assertEqual(o["status"],"structurally_linked");self.assertEqual(o["claims"][0]["references"][0]["candidate_record_indices"],[0]);self.assertEqual(o["claims"][0]["distinct_linked_count"],1);self.assertIn("no factual support",o["disclaimer"]);self.assertIn("CLAIM",a["plain_text"]);self.assertEqual(cli(r),(0,a))
    def test_ambiguous_missing_duplicate(self):
        r=req([rec(doi("10.5555/A")),rec(doi("10.5555/a")),rec(local("x")),rec(local("X"))],[claim("C",[doi("10.5555/a"),local("x"),local("x"),local("absent")])])
        p,a=cli(r);o=a["report"];c=o["claims"][0];self.assertEqual(p,0);self.assertEqual(o["status"],"review_required");self.assertEqual([x["status"] for x in c["references"]],["ambiguous","linked","linked","missing"]);self.assertEqual(c["references"][0]["candidate_record_indices"],[0,1]);self.assertEqual(c["references"][2]["duplicate_of"],1);self.assertEqual(c["distinct_linked_count"],1);self.assertEqual(o["unused_record_indices"],[3]);self.assertIn("ambiguous_identity",o["records"][0]["flags"])
    def test_unknowns(self):
        p,a=cli(req([rec(local("r"),title=None,loc=None,at=None,rights="unknown",statement=None),rec(None,rights="restricted")],[claim("c",[local("r")]),claim("c2",[])]))
        self.assertEqual(p,0);o=a["report"];self.assertEqual(o["status"],"review_required");self.assertEqual(o["records"][0]["flags"],["missing_title","missing_source_locator","unknown_observed_at","unknown_rights","missing_rights_statement"]);self.assertIn("declared_restricted",o["records"][1]["flags"]);self.assertIn("missing_identity",o["records"][1]["flags"]);self.assertIn("linked_record_requires_review",o["claims"][0]["flags"]);self.assertEqual(o["claims"][1]["flags"],["no_references"])
    def test_plain_text_literal(self):
        p,a=cli(req([rec(local("r"),title="Unicode \u2028 and 雪")],[claim("c",[local("r")],statement='Quote: "CLAIM" and <script>')]))
        self.assertEqual(p,0);self.assertIn("\\u2028",a["plain_text"]);self.assertNotIn("\u2028",a["plain_text"]);self.assertIn('Quote:',a["plain_text"])
    def test_identity_and_input_refusals(self):
        bad=[req([rec(doi("10.5555/a?x"))],[claim("c",[])]),req([rec(doi("http://doi.org/10.5555/a"))],[claim("c",[])]),req([rec(local("bad name"))],[claim("c",[])]),req([rec({"scheme":"isbn","value":"123"})],[claim("c",[])]),req([rec(local("r"),at="2026-02-30T00:00:00Z")],[claim("c",[])]),req([rec(local("r"),rights="licensed")],[claim("c",[])]),req([rec(local("r"),title="line\nnew")],[claim("c",[])]),req([], [claim("c",[]),claim("c",[])]),req([],[]),req([], [claim("c",[None])]),b'{"claims":[],"claims":[]}',b'{"records":NaN}',b' '*1048577]
        for r in bad:
            with self.subTest(r=str(r)[:70]):self.assertEqual(cli(r),(2,{"error":"invalid_request"}))
    def test_limits(self):
        recs=[rec(local("r"+str(i))) for i in range(256)]
        claims=[claim("c"+str(i),[local("r"+str(j)) for j in range(32)]) for i in range(128)]
        p,a=cli(req(recs,claims));self.assertEqual(p,0);self.assertEqual(a["report"]["counts"],{"records":256,"claims":128,"reference_occurrences":4096})
        for r in [req(recs+[rec(local("extra"))],claims),req([],claims+[claim("extra",[])]),req([], [claim("c",[local("a")]*65)]),req([],claims[:-1]+[claim("last",[local("r0")]*33)])]:self.assertEqual(cli(r),(2,{"error":"invalid_request"}))
    def test_empty_catalog(self):
        p,a=cli(req([], [claim("c",[local("x")])]))
        self.assertEqual(p,0);self.assertEqual(a["report"]["claims"][0]["references"][0]["status"],"missing")
if __name__=="__main__":unittest.main()
