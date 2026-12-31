import copy, json, pathlib, subprocess, sys, unittest
ROOT=pathlib.Path(__file__).resolve().parent
def manual(ids):
    return {"title":"Synthetic manual","sections":[{"id":x,"title":x.upper(),"level":1,"blocks":[]} for x in ids]}
def request(old=("keep","retire","former","missing"),new=("keep","new"),edges=(("retire","former"),("former","new"))):
    return {"old":manual(old),"new":manual(new),"mappings":[{"from":a,"to":b} for a,b in edges]}
def run(v,root=ROOT,raw=False):
    return subprocess.run([sys.executable,str(root/"anchor_migration.py")],input=v if raw else json.dumps(v).encode(),capture_output=True)
class Tests(unittest.TestCase):
    def good(self,v):
        p=run(v);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
    def bad(self,v,raw=False):
        p=run(v,raw=raw);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr),{"error":"invalid_request"})
    def test_chain_and_unresolved(self):
        r=self.good(request());self.assertEqual(r["redirect_index"],{"#s-retire":"#s-new","#s-former":"#s-new"})
        self.assertEqual(r["retained"],["#s-keep"]); self.assertEqual(r["unresolved"],["#s-missing"])
        self.assertEqual(r["added"],["#s-new"])
        self.assertEqual(r["chains"]["#s-retire"],["#s-retire","#s-former","#s-new"])
    def test_no_inference(self):
        v=request(("same","old"),("same","new"),());v["old"]["sections"][1]["title"]=v["new"]["sections"][1]["title"]="Identical title"
        r=self.good(v);self.assertEqual(r["redirect_index"],{});self.assertEqual(r["unresolved"],["#s-old"])
    def test_invalid_edges(self):
        for edges in [(("retire","former"),), (("retire","former"),("former","retire")), (("retire","retire"),), (("keep","new"),), (("unknown","new"),), (("retire","missing-target"),), (("retire","new"),("retire","keep")), (("retire","new"),("former","new")), (("retire","https://x"),), (("retire","#s-new"),)]:
            with self.subTest(edges=edges):self.bad(request(edges=edges))
    def test_zero_or_preserved_and_destination_kept(self):
        self.assertEqual(self.good(request(("same",),("same",),()))["retained"],["#s-same"])
        self.assertEqual(self.good(request(("same","old"),("same",),(("old","same"),)))["redirect_index"],{"#s-old":"#s-same"})
    def test_long_chain_oracle(self):
        ids=["x"+str(i) for i in range(120)];edges=list(zip(ids,ids[1:]+["final"]))
        r=self.good(request(ids,("final",),edges[::-1]))
        self.assertEqual(r["redirect_index"],{"#s-"+i:"#s-final" for i in ids})
        for i,k in enumerate(ids): self.assertEqual(r["chains"]["#s-"+k],["#s-"+j for j in ids[i:]+["final"]])
        self.bad(request(ids+["extra"],("final",),edges))
    def test_malformed_and_limits(self):
        for v in [None,[],{}, request(edges=()), request(edges=())]:
            if isinstance(v,dict) and "old" in v:
                v["mappings"]=[{"from":"retire","to":"new","extra":1}]
            self.bad(v)
        self.bad(b'{"old":{},"old":{},"new":{},"mappings":[]}',True)
        self.bad(b' ' * 524289,True)
        v=request();v["old"]["sections"][1]["id"]="keep";self.bad(v)
        v=request();v["new"]["sections"][0]["level"]=2;self.bad(v)
        v=request();v["mappings"]=[{"from":"retire","to":"new"}]*121;self.bad(v)
    def test_independent_compiler_anchor_oracle(self):
        v=request();r=self.good(v)
        for key in ("old","new"):
            p=subprocess.run([sys.executable,str(ROOT/"manual_pinned.py")],input=json.dumps(v[key]).encode(),capture_output=True,check=True)
            a=json.loads(p.stdout);actual={"#"+x["anchor"] for x in a["outline"]}
            self.assertEqual(actual,set(r[key+"_anchors"]))
        self.assertTrue(set(r["redirect_index"])<=set(r["old_anchors"])-set(r["new_anchors"]))
        self.assertTrue(set(r["redirect_index"].values())<=set(r["new_anchors"]))
    def test_pin_refusal(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as f:
            root=pathlib.Path(f);shutil.copy(ROOT/"anchor_migration.py",root)
            p=run(request(),root);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
            (root/"manual_pinned.py").write_text("raise RuntimeError('NOT EXECUTED')")
            p=run(request(),root);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout); self.assertEqual(json.loads(p.stderr),{"error":"invalid_request"})
if __name__=="__main__": unittest.main()

