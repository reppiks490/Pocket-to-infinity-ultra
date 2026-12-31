import collections,csv,io,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
def cli(obj=None,raw=None,csv_mode=False):
    p=subprocess.run([sys.executable,"-I","-B",str(HERE/"latin_square.py")]+(["--csv"] if csv_mode else []),
        input=raw if raw is not None else json.dumps(obj).encode(),capture_output=True,timeout=10)
    return p
def q(n,seed=42):return {"treatments":[f"Material {i}" for i in range(n)],"seed":seed}
class Tests(unittest.TestCase):
    def test_latin_property_oracle(self):
        for n in (2,3,4,5,8,16,32):
            for seed in (0,42,2**64-1):
                with self.subTest(n=n,seed=seed):
                    p=cli(q(n,seed));self.assertEqual(p.returncode,0)
                    a=json.loads(p.stdout);s=a["schedule"];t={x["id"] for x in a["treatments"]}
                    self.assertEqual(len(s),n*n)
                    self.assertEqual(len({(x["row_id"],x["column_id"]) for x in s}),n*n)
                    totals=collections.Counter(x["treatment_id"] for x in s)
                    self.assertEqual(totals,collections.Counter({v:n for v in t}))
                    for axis in ("row_id","column_id"):
                        groups=collections.defaultdict(list)
                        for x in s:groups[x[axis]].append(x["treatment_id"])
                        self.assertEqual(len(groups),n)
                        self.assertTrue(all(len(v)==n and set(v)==t for v in groups.values()))
                    self.assertTrue(a["diagnostics"]["all_rows_balanced"])
                    self.assertTrue(a["diagnostics"]["all_columns_balanced"])
                    self.assertTrue(a["diagnostics"]["all_treatment_totals_balanced"])
    def test_canonical(self):
        a=json.loads(cli({"treatments":["One","Two","Three"]}).stdout)
        self.assertEqual(a["seed"],None)
        self.assertEqual([r["treatment_id"] for r in a["schedule"]],
                         ["T01","T02","T03","T02","T03","T01","T03","T01","T02"])
    def test_seeded_stability(self):
        a=cli(q(5,42)).stdout;self.assertEqual(a,cli(q(5,42)).stdout)
        b=cli(q(5,43)).stdout;self.assertNotEqual(a,b)
        x=json.loads(a);y=json.loads(b)
        self.assertEqual(x["treatments"],y["treatments"])
        self.assertEqual(set(x["row_order"]),set(y["row_order"]))
        self.assertEqual(set(x["column_order"]),set(y["column_order"]))
        self.assertNotEqual([(r["row_id"],r["column_id"],r["treatment_id"]) for r in x["schedule"]],
                            [(r["row_id"],r["column_id"],r["treatment_id"]) for r in y["schedule"]])
    def test_csv_roundtrip(self):
        obj={"treatments":["Material, one","Material \"two\"","Élan"],"seed":2}
        a=json.loads(cli(obj).stdout)
        p=cli(obj,csv_mode=True);self.assertEqual(p.returncode,0)
        rows=list(csv.DictReader(io.StringIO(p.stdout.decode("utf-8"),newline="")))
        self.assertEqual(rows,[{k:str(v) for k,v in x.items()} for x in a["schedule"]])
    def test_refusals(self):
        for obj in ({},{"treatments":["x"]},{"treatments":["x","x"]},{"treatments":["x","y"],"seed":True},
          {"treatments":["x","y"],"seed":-1},{"treatments":["x","y"],"seed":2**64},
          {"treatments":["x","y"],"seed":None},{"treatments":["x","y"],"extra":0},
          {"treatments":["x","=1+1"]},{"treatments":["x"," y"]},{"treatments":["x","y\n"]},q(33)):
            p=cli(obj,csv_mode=True);self.assertEqual((p.returncode,p.stdout),(2,b""))
        for raw in (b'\xff',b'NaN',b'{"treatments":["x","y"],"seed":1,"seed":2}',b' '*65537):
            self.assertEqual(cli(raw=raw).returncode,2)
if __name__=="__main__":unittest.main()
