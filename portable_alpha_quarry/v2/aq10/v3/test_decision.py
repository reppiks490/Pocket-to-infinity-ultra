"""AQ10 V3-A fixed materials decision CLI tests."""
import base64,hashlib,itertools,io,json,pathlib,random,subprocess,sys,unittest,zipfile,xml.etree.ElementTree as E
def execute(raw):
    p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("decision.py"))],input=raw,capture_output=True)
    return p.returncode,json.loads(p.stdout)
def cli(q):return execute(json.dumps(q).encode())
def example():
    return {"assumptions":{"title":"Synthetic material","quantities":[2,4],"unit_cost_cents":[3,9],"batches":[1,3],"fixed_cost_cents":5},
            "constraints":{"min_units":4,"max_units":9,"max_worst_cost_cents":70},
            "uncertainty":{"reserve_per_unit_cents":2,"fixed_reserve_cents":3},"objective":"min_worst_case_cost_cents"}
class Test(unittest.TestCase):
    def result(self,q):
        c,o=cli(q);self.assertEqual(c,0);return o
    def check(self,q,o):
        a=q["assumptions"];c=q["constraints"];u=q["uncertainty"];expected=[]
        for i,(qty,cost,batch) in enumerate(itertools.product(a["quantities"],a["unit_cost_cents"],a["batches"]),1):
            units=qty*batch;nominal=a["fixed_cost_cents"]+units*cost;worst=nominal+u["fixed_reserve_cents"]+units*u["reserve_per_unit_cents"]
            reasons=[]
            if units<c["min_units"]:reasons.append("below_min_units")
            if units>c["max_units"]:reasons.append("above_max_units")
            if worst>c["max_worst_cost_cents"]:reasons.append("above_worst_cost_limit")
            expected.append((i,units,nominal,worst,reasons))
        actual=[(r["scenario"],r["total_units"],r["nominal_cost_cents"],r["worst_case_cost_cents"],r["reasons"]) for r in o["decision"]["scenarios"]]
        self.assertEqual(actual,expected)
        objective=2 if q["objective"]=="min_nominal_cost_cents" else 3
        ordered=sorted((r for r in expected if not r[4]),key=lambda r:(r[objective],r[0]))
        self.assertEqual(o["decision"]["ranked_feasible_ids"],[r[0] for r in ordered])
        self.assertEqual(o["decision"]["selected_id"],ordered[0][0] if ordered else None)
        self.assertEqual(o["workbook_reconciliation"]["cached_cells_checked"],7*len(expected))
        self.assertEqual(o["dependency_audit"]["formulas"],7*len(expected))
        self.assertEqual(o["dependency_audit"]["edges"],10*len(expected))
        self.assertEqual(o["control_reconciliation"]["status"],"pass")
        self.assertEqual(len(o["control_reconciliation"]["groups"]),2*len(expected))
        workbook=base64.b64decode(o["workbook_base64"]);self.assertEqual(hashlib.sha256(workbook).hexdigest(),o["workbook_reconciliation"]["workbook_sha256"])
        with zipfile.ZipFile(io.BytesIO(workbook)) as z:
            self.assertEqual(len(z.namelist()),6);self.assertIsNone(z.testzip())
            ns={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            rows=E.fromstring(z.read("xl/worksheets/sheet2.xml")).findall("m:sheetData/m:row",ns)
            for i,units,nominal,worst,reasons in expected:
                vals={e.get("r")[0]:int(e.find("m:v",ns).text) for e in rows[i]}
                self.assertEqual((vals["A"],vals["F"],vals["H"]),(i,units,nominal))
    def test_decision(self):
        q=example();o=self.result(q);self.check(q,o);self.assertTrue(o["decision"]["ranked_feasible_ids"])
        self.assertTrue(any(r["reasons"] for r in o["decision"]["scenarios"]))
    def test_objectives(self):
        q=example();q["assumptions"]={"title":"Objective change","quantities":[10,1],"unit_cost_cents":[0],"batches":[1],"fixed_cost_cents":5};q["constraints"]={"min_units":1,"max_units":10,"max_worst_cost_cents":100}
        q["objective"]="min_nominal_cost_cents";a=self.result(q);self.check(q,a)
        q["objective"]="min_worst_case_cost_cents";b=self.result(q);self.check(q,b)
        self.assertEqual(a["workbook_base64"],b["workbook_base64"]);self.assertEqual(a["decision"]["selected_id"],1)
        self.assertEqual(b["decision"]["selected_id"],2);self.assertEqual(b["decision"]["scenarios"][0]["worst_case_cost_cents"],28)
    def test_policy_change(self):
        q=example();a=self.result(q)
        q["uncertainty"]["reserve_per_unit_cents"]=100;b=self.result(q);self.check(q,b)
        self.assertEqual(a["workbook_base64"],b["workbook_base64"])
        self.assertIsNone(b["decision"]["selected_id"])
        self.assertEqual(a["dependency_audit"],b["dependency_audit"])
    def test_fixed_edit(self):
        q=example();a=self.result(q);q["assumptions"]["fixed_cost_cents"]+=7;b=self.result(q);self.check(q,b)
        self.assertNotEqual(a["workbook_base64"],b["workbook_base64"]);self.assertEqual(a["dependency_audit"],b["dependency_audit"])
        self.assertTrue(all(y["nominal_cost_cents"]-x["nominal_cost_cents"]==7 for x,y in zip(a["decision"]["scenarios"],b["decision"]["scenarios"])))
    def test_bound(self):
        q=example();q["assumptions"]["quantities"]=list(range(1,8));q["assumptions"]["unit_cost_cents"]=[1,2];q["assumptions"]["batches"]=[1,2]
        self.check(q,self.result(q))
        q["assumptions"]["quantities"].append(8);self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
    def test_refusal(self):
        for key,val in [("objective","arbitrary"),("uncertainty",{"reserve_per_unit_cents":-1,"fixed_reserve_cents":0}),("constraints",{"min_units":10,"max_units":1,"max_worst_cost_cents":1}),("uncertainty",{"reserve_per_unit_cents":True,"fixed_reserve_cents":0})]:
            q=example();q[key]=val;self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
        q=example();q["assumptions"]["quantities"]=[100000];q["assumptions"]["batches"]=[1000];q["assumptions"]["unit_cost_cents"]=[10000000]
        self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
        self.assertEqual(execute(b'{"assumptions":{},"assumptions":{}}'),(2,{"error":"invalid_request"}))
    def test_seeded(self):
        rng=random.Random(105050)
        for _ in range(20):
            q=example();q["assumptions"]["quantities"]=rng.sample(range(1,12),2);q["assumptions"]["unit_cost_cents"]=rng.sample(range(0,12),2);q["assumptions"]["batches"]=rng.sample(range(1,6),2)
            q["constraints"]["min_units"]=rng.randint(0,15);q["constraints"]["max_units"]=rng.randint(16,50);q["constraints"]["max_worst_cost_cents"]=rng.randint(0,300)
            q["uncertainty"]["reserve_per_unit_cents"]=rng.randint(0,8);q["objective"]=rng.choice(["min_nominal_cost_cents","min_worst_case_cost_cents"])
            self.check(q,self.result(q))
if __name__=="__main__":unittest.main()
