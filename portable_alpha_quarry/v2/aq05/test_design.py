import itertools,json,pathlib,subprocess,sys,unittest
from collections import Counter
HERE=pathlib.Path(__file__).resolve().parent
def cli(obj=None,raw=None):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"design_studio.py")],
        input=raw if raw is not None else json.dumps(obj).encode(),
        capture_output=True,timeout=10)
    return p.returncode,json.loads(p.stdout)
def fixture():
    return json.loads((HERE/"example.json").read_text())
class TestDesign(unittest.TestCase):
    def test_full_factorial_oracle(self):
        q=fixture()
        status,out=cli(q);self.assertEqual(status,0)
        expected=set(itertools.product(*[f["levels"] for f in q["factors"]]))
        self.assertEqual(len(out["treatments"]),6)
        self.assertEqual(len(out["runs"]),18)
        for b in range(1,4):
            rows=[r for r in out["runs"] if r["block"]==b]
            combos=[tuple(r["levels"][f["name"]] for f in q["factors"]) for r in rows]
            self.assertEqual(Counter(combos),Counter({v:1 for v in expected}))
            self.assertEqual([r["position"] for r in rows],list(range(1,7)))
            self.assertEqual(set(r["treatment_id"] for r in rows),set(range(1,7)))
            for r in rows:self.assertEqual(r["levels"],out["treatments"][r["treatment_id"]-1]["levels"])
        self.assertTrue(out["diagnostics"]["all_margins_balanced"])
        self.assertTrue(out["diagnostics"]["all_blocks_complete"])
    def test_seed_repeatability_and_order(self):
        q=fixture()
        first=cli(q)[1]
        self.assertEqual(cli(q)[1],first)
        q["seed"]=43
        self.assertNotEqual([r["treatment_id"] for r in cli(q)[1]["runs"]],
                            [r["treatment_id"] for r in first["runs"]])
        self.assertEqual(cli(q)[1]["treatments"],first["treatments"])
    def test_one_factor_and_bounds(self):
        q={"factors":[{"name":"A","levels":["α","β"]}],"blocks":1,"seed":2**64-1}
        out=cli(q)[1]
        self.assertEqual(out["diagnostics"]["run_count"],2)
        self.assertTrue(out["diagnostics"]["all_margins_balanced"])
        # Exactly 512 treatments, 8 blocks = 4096 runs.
        q={"factors":[{"name":f"F{i}","levels":[str(j) for j in range(8)]} for i in range(3)],"blocks":8,"seed":1}
        status,out=cli(q); self.assertEqual(status,0)
        self.assertEqual(out["diagnostics"]["run_count"],4096)
        self.assertTrue(out["diagnostics"]["all_blocks_complete"])
        q["blocks"]=9
        self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
        q["blocks"]=1;q["factors"].append({"name":"F4","levels":["a","b"]})
        self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
    def test_negative_inputs(self):
        variants=[]
        for change in ({"blocks":True},{"blocks":0},{"blocks":21},{"seed":-1},{"seed":2**64},{"seed":1.2},{"seed":True},{"factors":[]},{"factors":[{"name":"Bad name","levels":["x","y"]}]},
           {"factors":[{"name":"A","levels":["x","x"]}]},{"factors":[{"name":"A","levels":["x"]}]},
           {"factors":[{"name":"A","levels":["x","y\n"]}]},{"factors":[{"name":"A","levels":["x","y"]},{"name":"A","levels":["x","y"]}]},{"extra":0}):
            q=fixture();q.update(change);variants.append(q)
        for q in variants:self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
    def test_parser_refusals(self):
        for raw in (b'\xff',b'NaN',b'{"factors":[],"blocks":1,"seed":2,"seed":3}',b' '*131073,b'['*1100+b']'*1100):
            self.assertEqual(cli(raw=raw),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
