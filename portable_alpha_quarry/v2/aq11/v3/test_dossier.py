"""Actual fixed CLI tests for the exception dossier."""
import copy,decimal,hashlib,json,random,subprocess,sys,unittest
from pathlib import Path
CLI_COUNT=0
def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def invoke(req,raw=None):
    global CLI_COUNT
    CLI_COUNT+=1
    cmd=[sys.executable,"-B"]+(["-c",CLI_CODE] if "CLI_CODE" in globals() else [str(Path(__file__).with_name("dossier.py"))])
    p=subprocess.run(cmd,input=raw if raw is not None else json.dumps(req),text=True,capture_output=True,timeout=15)
    if p.stderr:raise AssertionError(p.stderr)
    return p.returncode,json.loads(p.stdout)
def row(k,u,q,p,a):return {"key":k,"unit":u,"quantity":q,"unit_price":p,"amount":a}
def control(k,u,t):return {"key":k,"unit":u,"total":t}
def base(rows,controls,scale=2,mode="half_even",at="aggregate",link=None,unit="credits"):
    return {"inventory":{"rows":rows,"rounding":mode,"amount_scale":scale,"value_unit":unit},"controls":controls,"round_at":at,"aq10_link":link}
def scenario(b,id,changes):
    return {"id":id,"baseline_sha256":sha(b),"adjustments":[{"index":i,"original_row_sha256":sha(b["inventory"]["rows"][i]),"original_amount":b["inventory"]["rows"][i]["amount"],"new_amount":v} for i,v in changes]}
def dossier(b,ss=()):
    rc,r=invoke({"baseline":b,"scenarios":list(ss)})
    assert rc==0,(rc,r)
    return r
class DossierTests(unittest.TestCase):
    def test_offsetting_errors_and_explicit_corrections(self):
        b=base([row(["x"],"kg","1","2","3"),row(["x"],"kg","1","2","1")],[control(["x"],"kg","4")])
        r=dossier(b,[scenario(b,"fix",[(0,"2"),(1,"2")]),scenario(b,"partial",[(0,"2")])])
        self.assertEqual(r["baseline"]["status"],"review_required")
        self.assertEqual(r["baseline"]["controls"]["status"],"pass")
        self.assertEqual(r["baseline"]["identity"]["groups"][0]["mismatch_indices"],[0,1])
        self.assertEqual(r["scenarios"][0]["report"]["status"],"balanced")
        self.assertEqual(r["scenarios"][1]["report"]["status"],"review_required")
        self.assertEqual(r["scenarios"][0]["effects"][0]["net_amount_change"],"0.00")
        self.assertEqual(r["scenarios"][1]["effects"][0]["net_amount_change"],"-1.00")
        self.assertEqual(r["baseline_sha256"],sha(b));self.assertEqual(b["inventory"]["rows"][0]["amount"],"3")
    def test_mixed_units_and_typed_keys(self):
        b=base([row([True],"kg","1","1","1"),row([True],"m","1","1","1"),row([1],"kg","1","2","2")],
               [control([True],"kg","1"),control([True],"m","1"),control([1],"kg","2")])
        r=dossier(b)["baseline"]
        self.assertEqual(r["status"],"review_required")
        self.assertEqual(r["controls"]["status"],"pass")
        self.assertEqual(len(r["identity"]["groups"]),3);self.assertEqual(len(r["identity"]["mixed_unit_items"]),1)
        self.assertIsNone(r["identity"]["mixed_unit_items"][0]["quantity_total"])
    def test_rounding_zero_and_missing_controls(self):
        b=base([row(["x"],"pcs","1","0.005","0"),row(["x"],"pcs","1","0.005","0"),row(["z"],"pcs","0","8","0")],[control(["x"],"pcs","0")])
        r=dossier(b)["baseline"]
        self.assertEqual(r["identity"]["groups"][0]["rounding_scope_delta"],"0.01")
        self.assertTrue(r["identity"]["rows"][2]["zero_quantity"])
        self.assertEqual(r["status"],"review_required");self.assertEqual(r["controls"]["groups"][1]["issues"],["missing_control"])
    def test_tampered_adjustments_refused(self):
        b=base([row(["x"],"kg","2","3","7")],[control(["x"],"kg","6")])
        s=scenario(b,"fix",[(0,"6")]);good=dossier(b,[s])
        self.assertEqual(good["scenarios"][0]["report"]["status"],"balanced")
        for field,v in (("baseline_sha256","0"*64),("id","!!!")):
            t=copy.deepcopy(s);t[field]=v;self.assertEqual(invoke({"baseline":b,"scenarios":[t]})[0],2)
        for field,v in (("original_row_sha256","0"*64),("original_amount","7.00"),("new_amount","0.001"),("index",True)):
            t=copy.deepcopy(s);t["adjustments"][0][field]=v;self.assertEqual(invoke({"baseline":b,"scenarios":[t]})[0],2)
        t=copy.deepcopy(s);t["adjustments"]*=2
        self.assertEqual(invoke({"baseline":b,"scenarios":[t]})[0],2)
        self.assertEqual(invoke({"baseline":b,"scenarios":[s,s]})[0],2)
    def test_aq10_receipt_exact_handoff(self):
        a={"title":"Synthetic test","quantities":[2],"unit_cost_cents":[3],"batches":[2],"fixed_cost_cents":1}
        receipt={"assumptions":a,"rows":[{"scenario":1,"quantity_per_batch":2,"unit_cost_cents":3,"batches":2,"fixed_cost_cents":1,"total_units":4,"variable_cost_cents":12,"total_cost_cents":13}],"scenario_count":1,"cost_unit":"integer cents"}
        link={"receipt":receipt,"scenario":1,"key":["material"],"unit":"pcs","component":"variable_cost_cents"}
        b=base([row(["material"],"pcs","4","3","12")],[control(["material"],"pcs","12")],scale=0,unit="cents",link=link)
        r=dossier(b)["baseline"];self.assertEqual(r["status"],"balanced");self.assertEqual(r["aq10_link"]["declared_control_cents"],12)
        bad=copy.deepcopy(b);bad["aq10_link"]["receipt"]["rows"][0]["variable_cost_cents"]=11
        self.assertEqual(invoke({"baseline":bad,"scenarios":[]})[0],2)
        bad=copy.deepcopy(b);bad["controls"][0]["total"]="13"
        self.assertEqual(invoke({"baseline":bad,"scenarios":[]})[0],2)
    def test_generated_conservation_oracle(self):
        rng=random.Random(916);D=decimal.Decimal
        for _ in range(28):
            mode=rng.choice(["half_even","half_up"]);q=decimal.ROUND_HALF_EVEN if mode=="half_even" else decimal.ROUND_HALF_UP
            inputs=[];updates=[];expected=[];original=[]
            for i in range(rng.randrange(1,7)):
                qty=D(rng.randrange(-20,21))/D(10);price=D(rng.randrange(0,30))/D(100)
                x=(qty*price).quantize(D(".01"),rounding=q);decl=x+D(rng.randrange(-2,3))/D(100)
                expected.append(x);original.append(decl)
                inputs.append(row(["x"],"pcs",str(qty),str(price),str(decl)));updates.append((i,str(x)))
            b=base(inputs,[control(["x"],"pcs",str(sum(expected,D(0))))],mode=mode)
            r=dossier(b,[scenario(b,"fix",updates)])
            self.assertEqual(D(r["baseline"]["identity"]["groups"][0]["amount_delta"]),sum(original,D(0))-sum(expected,D(0)))
            self.assertEqual(D(r["scenarios"][0]["effects"][0]["net_amount_change"]),sum(expected,D(0))-sum(original,D(0)))
            self.assertEqual(r["scenarios"][0]["report"]["status"],"balanced")
    def test_boundaries_and_invalid(self):
        rows=[row(["x"],"pcs","0","1","0")]*512
        b=base(rows,[control(["x"],"pcs","0")]);self.assertEqual(dossier(b)["baseline"]["status"],"balanced")
        bad=copy.deepcopy(b);bad["inventory"]["rows"].append(rows[0]);self.assertEqual(invoke({"baseline":bad,"scenarios":[]})[0],2)
        one=base([row(["x"],"pcs","1","1","1")],[control(["x"],"pcs","1")]);one["inventory"]["rows"][0]["key"]=["a"]*8
        self.assertEqual(invoke({"baseline":one,"scenarios":[]})[0],2)
        self.assertEqual(invoke(None,raw='{"baseline":{},"baseline":{},"scenarios":[]}')[0],2)
if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(DossierTests)
    outcome=unittest.TextTestRunner(verbosity=2).run(suite)
    print("CLI_INVOCATIONS",CLI_COUNT);sys.exit(not outcome.wasSuccessful())
