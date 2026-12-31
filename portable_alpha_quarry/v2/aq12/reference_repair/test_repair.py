import copy,json,pathlib,subprocess,sys,tempfile,shutil,unittest
ROOT=pathlib.Path(__file__).resolve().parent
def section(sid,level=1,targets=()):
    return {"id":sid,"title":sid.upper(),"level":level,"blocks":[{"type":"paragraph","text":"Literal & plain"},{"type":"bullets","items":["One","Two"]}]+[{"type":"reference","label":"See "+t,"target":t} for t in targets]}
def example():
    return {"apply":True,"old":{"title":"Old","sections":[section("keep",1,("legacy",)),section("legacy"),section("middle"),section("lost")]},
            "new":{"title":"New","sections":[section("keep",1,("legacy","legacy","lost","ghost","keep")),section("current",2,("middle",))]},
            "mappings":[{"from":"legacy","to":"middle"},{"from":"middle","to":"current"}]}
def run(v,root=ROOT):
    return subprocess.run([sys.executable,str(root/"reference_repair.py")],input=v if isinstance(v,bytes) else json.dumps(v).encode(),capture_output=True)
def compile_manual(m):
    p=subprocess.run([sys.executable,str(ROOT/"manual_pinned.py")],input=json.dumps(m).encode(),capture_output=True,check=True)
    return json.loads(p.stdout)
class Tests(unittest.TestCase):
    def good(self,v):
        p=run(v);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
    def bad(self,v,root=ROOT):
        p=run(v,root);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr),{"error":"invalid_request"})
    def test_compound(self):
        v=example();r=self.good(v);expected=copy.deepcopy(v["new"])
        expected["sections"][0]["blocks"][2]["target"]="current"
        expected["sections"][0]["blocks"][3]["target"]="current"
        expected["sections"][1]["blocks"][2]["target"]="current"
        self.assertEqual(r["manual"],expected)
        self.assertEqual(r["repaired"],[{"source":"keep","block_index":2,"from":"legacy","to":"current"},{"source":"keep","block_index":3,"from":"legacy","to":"current"},{"source":"current","block_index":2,"from":"middle","to":"current"}])
        self.assertEqual(r["before_counts"],{"sections":2,"resolved":1,"broken":5})
        self.assertEqual(r["after_counts"],{"sections":2,"resolved":4,"broken":2})
        self.assertEqual([(x["source"],x["target"]) for x in r["remaining_broken"]],[("keep","lost"),("keep","ghost")])
        self.assertEqual(r["before_counts"],compile_manual(v["new"])["counts"]);self.assertEqual(r["after_counts"],compile_manual(r["manual"])["counts"])
    def test_unused_and_noop(self):
        v=example();v["new"]["sections"]=[section("keep"),section("current")]
        r=self.good(v);self.assertEqual(r["manual"],v["new"]);self.assertEqual(r["repaired"],[]);self.assertEqual(r["unused_mapping_sources"],["legacy","middle"])
        v["mappings"]=[];self.assertEqual(self.good(v)["manual"],v["new"])
    def test_independent_many_reference_oracle(self):
        v=example();targets=("legacy","ghost","middle","keep","lost","current")*3
        v["new"]["sections"]=[section("keep",1,targets),section("current",2)]
        r=self.good(v);exp=["current" if x in {"legacy","middle"} else x for x in targets]
        self.assertEqual([x["target"] for x in r["manual"]["sections"][0]["blocks"][2:]],exp)
        self.assertEqual(len(r["repaired"]),6);self.assertEqual(r["after_counts"]["broken"],6)
        self.assertEqual(r["before_counts"]["broken"],12)
        self.assertEqual(r["after_counts"],compile_manual(r["manual"])["counts"])
    def test_mapping_refusals(self):
        for pairs in [(("legacy","middle"),), (("legacy","middle"),("middle","legacy")), (("legacy","current"),("middle","current")), (("keep","current"),), (("legacy","unknown"),), (("unknown","current"),), (("legacy","current"),("legacy","keep")), (("legacy","https://x"),)]:
            v=example();v["mappings"]=[{"from":a,"to":b} for a,b in pairs]
            with self.subTest(pairs=pairs):self.bad(v)
    def test_explicit_optin(self):
        for x in (False,1,"true",None,[]):
            v=example();v["apply"]=x;self.bad(v)
        v=example();del v["apply"];self.bad(v)
    def test_schema_and_limit(self):
        for v in (None,[],{},b'{"apply":true,"apply":true}',b' '*524289,b'\xff'):
            self.bad(v if isinstance(v,bytes) else json.dumps(v).encode())
        v=example();v["new"]["sections"][1]["id"]="keep";self.bad(v)
        v=example();v["new"]["sections"][0]["blocks"][2]["target"]="https://x";self.bad(v)
        v=example();v["old"]["sections"][0]["blocks"]=[{"type":"paragraph","text":"x"*2000}]*20
        v["old"]["sections"]*=7
        for i,s in enumerate(v["old"]["sections"]):v["old"]["sections"][i]=copy.deepcopy(s);v["old"]["sections"][i]["id"]="s"+str(i)
        # exceed total or per-version bound, even with otherwise valid blocks
        self.bad(v)
    def test_pin_refusal(self):
        for badpin in ("manual_pinned.py","migration_pinned.py"):
            with tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d)
                for n in ("reference_repair.py","manual_pinned.py","migration_pinned.py"):shutil.copy(ROOT/n,p/n)
                (p/badpin).write_text("raise RuntimeError('not executed')")
                self.bad(example(),p)
                (p/badpin).unlink();self.bad(example(),p)
if __name__=="__main__":unittest.main()
