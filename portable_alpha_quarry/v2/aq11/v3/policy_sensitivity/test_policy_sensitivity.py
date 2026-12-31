"""Actual sensitivity CLI with independent Decimal policy/typed-group oracle."""
import hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
from decimal import Decimal,ROUND_HALF_EVEN,ROUND_HALF_UP
P=pathlib.Path(__file__).with_name("policy_sensitivity.py")
def compact(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def sha(o):return hashlib.sha256(compact(o)).hexdigest()
def row(key,price,amount="0",q="1",unit="pcs"):
    return {"key":[key],"unit":unit,"quantity":q,"unit_price":price,"amount":amount}
def control(k,total,unit="pcs"):return {"key":[k],"unit":unit,"total":total}
def req(rows,controls,options,policies=None,scale=0):
    source={"inventory":{"rows":rows,"amount_scale":scale,"value_unit":"cents"},"controls":controls,"aq10_link":None}
    a=[{"id":id,"index":i,"original_row_sha256":sha(rows[i]),"original_amount":rows[i]["amount"],"new_amount":v} for id,i,v in options]
    return {"operation":"compare_rounding_policy_alternatives","source":source,"source_sha256":sha(source),
            "policies":policies or [{"id":"even","rounding":"half_even","round_at":"aggregate"},{"id":"up","rounding":"half_up","round_at":"aggregate"}],"alternatives":a}
def cli(o):
    r=subprocess.run([sys.executable,"-I","-B",str(P)],input=o if isinstance(o,bytes) else compact(o),capture_output=True,timeout=45)
    return r.returncode,json.loads(r.stdout)
class Cases(unittest.TestCase):
    def ok(self,o):
        c,p=cli(o);self.assertEqual(c,0,p);self.assertIsNone(p["selected_alternative"]);self.assertIsNone(p["selected_policy"]);self.assertFalse(p["applied"]);self.assertEqual(p["source_sha256"],o["source_sha256"]);return p
    def refuse(self,o):
        c,p=cli(o);self.assertEqual(c,2,p);self.assertIn("error",p);self.assertNotIn("combinations",p)
    def test_first_only_tie(self):
        r=req([row("x","2.5")],[control("x","2")],[("two",0,"2"),("three",0,"3")])
        p=self.ok(r);self.assertEqual(p["classification_counts"],{"both":0,"first_only":1,"second_only":0,"neither":2})
        x=next(y for y in p["combinations"] if y["selected_ids"]==["two"])
        self.assertEqual(x["classification"],"first_only")
        self.assertEqual([v["groups"][0]["expected_per_row_product_total"] for v in x["by_policy"]],["2","3"])
        self.assertEqual([v["groups"][0]["after_declared_total"] for v in x["by_policy"]],["2","2"])
        self.assertEqual(p["row_sha256"],[sha(r["source"]["inventory"]["rows"][0])])
    def test_second_only_negative_tie(self):
        p=self.ok(req([row("x","2.5",q="-1")],[control("x","-3")],[("two",0,"-2"),("three",0,"-3")]))
        self.assertEqual(p["classification_counts"],{"both":0,"first_only":0,"second_only":1,"neither":2})
    def test_both_same_rounding_different_scope(self):
        policies=[{"id":"row","rounding":"half_even","round_at":"per_row"},{"id":"agg","rounding":"half_even","round_at":"aggregate"}]
        r=req([row("x","1.5"),row("x","1.5")],[control("x","4")],[("a",0,"2"),("b",1,"2")],policies)
        p=self.ok(r);self.assertEqual(p["classification_counts"],{"both":1,"first_only":0,"second_only":0,"neither":3})
        x=next(y for y in p["combinations"] if y["classification"]=="both")
        for v in x["by_policy"]:
            g=v["groups"][0];self.assertEqual(g["expected_per_row_product_total"],"4");self.assertEqual(g["rounded_aggregate_product"],"3");self.assertEqual(g["rounding_scope_delta"],"-1")
            self.assertEqual(g["before_declared_total"],"0");self.assertEqual(g["after_declared_total"],"4");self.assertEqual(g["net_amount_change"],"4");self.assertTrue(g["conserved"])
    def test_typed_group_and_mixed_unit(self):
        r=req([row(True,"1"),row(1,"2")],[control(True,"1"),control(1,"2")],[("a",0,"1"),("b",1,"2")])
        p=self.ok(r);x=next(y for y in p["combinations"] if y["classification"]=="both")
        self.assertEqual([g["key"] for g in x["by_policy"][0]["groups"]],[[True],[1]])
        r=req([row("x","1"),row("x","2",unit="kg")],[control("x","1"),control("x","2",unit="kg")],[("a",0,"1"),("b",1,"2")]);p=self.ok(r);self.assertEqual(p["classification_counts"]["both"],0)
    def test_exact_hypothetical_and_duplicate_literals(self):
        r=req([row("x","2")],[control("x","2")],[("a",0,"2"),("b",0,"2.0")]);p=self.ok(r)
        both=[x for x in p["combinations"] if x["classification"]=="both"]
        self.assertEqual(len(both),2);self.assertNotEqual(both[0]["hypothetical_source_sha256"],both[1]["hypothetical_source_sha256"])
        for a in both:
            copy=json.loads(json.dumps(r["source"]));copy["inventory"]["rows"][0]["amount"]="2" if a["selected_ids"]==["a"] else "2.0"
            self.assertEqual(a["hypothetical_source_sha256"],sha(copy))
    def test_refusals(self):
        r=req([row("x","2")],[control("x","2")],[("a",0,"2")]);bad=json.loads(json.dumps(r));bad["source_sha256"]="0"*64;self.refuse(bad)
        bad=json.loads(json.dumps(r));bad["policies"][1]["rounding"]="half_even";self.refuse(bad)
        bad=json.loads(json.dumps(r));bad["alternatives"][0]["original_row_sha256"]="0"*64;self.refuse(bad)
        bad=json.loads(json.dumps(r));bad["alternatives"][0]["new_amount"]="0.0";self.refuse(bad)
        bad=json.loads(json.dumps(r));bad["alternatives"][0]["new_amount"]="NaN";self.refuse(bad)
        self.refuse(b'{"operation":"a","operation":"b"}')
        self.refuse(b" "*262145)
    def test_source_only_control_and_aq10(self):
        r=req([row("x","2")],[control("other","2")],[("a",0,"2")]);p=self.ok(r)
        self.assertEqual(p["classification_counts"]["both"],0)
        g=p["combinations"][1]["by_policy"][0]["groups"]
        self.assertEqual([v["control_issues"] for v in g],[["missing_control"],["missing_source"]])
        self.assertIsNone(g[1]["after_declared_total"]);self.assertEqual(g[1]["net_amount_change"],"0")
        r=req([row("x","3","7",q="2"),row("x","3","5",q="2")],[control("x","12")],[("a",0,"6"),("b",1,"6")])
        receipt={"assumptions":{"title":"Synthetic","quantities":[2],"unit_cost_cents":[3],"batches":[2],"fixed_cost_cents":1},"rows":[{"scenario":1,"quantity_per_batch":2,"unit_cost_cents":3,"batches":2,"fixed_cost_cents":1,"total_units":4,"variable_cost_cents":12,"total_cost_cents":13}],"scenario_count":1,"cost_unit":"integer cents"}
        r["source"]["aq10_link"]={"receipt":receipt,"scenario":1,"key":["x"],"unit":"pcs","component":"variable_cost_cents"}
        r["source_sha256"]=sha(r["source"]);p=self.ok(r);self.assertEqual(p["classification_counts"]["both"],1)
        self.assertEqual(p["policy_baselines"][0]["baseline_aq10_link"],p["policy_baselines"][1]["baseline_aq10_link"])
        r["source"]["aq10_link"]["receipt"]["rows"][0]["variable_cost_cents"]=13;r["source_sha256"]=sha(r["source"]);self.refuse(r)
    def test_combination_bounds(self):
        rows=[row(str(i),"1") for i in range(8)];cs=[control(str(i),"1") for i in range(8)]
        p=self.ok(req(rows,cs,[(f"a{i}",i,"1") for i in range(8)]));self.assertEqual(p["evaluated_combinations"],256)
        rows.append(row("8","1"));cs.append(control("8","1"));self.refuse(req(rows,cs,[(f"a{i}",i,"1") for i in range(9)]))
    def test_seeded_decimal_oracle(self):
        rng=random.Random(1103)
        for _ in range(20):
            prices=[rng.choice(["0.5","1.5","2.5","1","2"]) for i in range(2)]
            target=rng.randrange(0,7);r=req([row("x",p) for p in prices],[control("x",str(target))],
                [(f"r{i}-{v}",i,str(v)) for i in range(2) for v in (1,2,3)])
            answer=self.ok(r);counts={k:0 for k in ("both","first_only","second_only","neither")}
            for x in answer["combinations"]:
                vals=[Decimal(0),Decimal(0)]
                for id in x["selected_ids"]:
                    i,v=id[1:].split("-");vals[int(i)]=Decimal(v)
                truth=[]
                for mode in (ROUND_HALF_EVEN,ROUND_HALF_UP):
                    wanted=[Decimal(v).quantize(Decimal(1),rounding=mode) for v in prices]
                    truth.append(vals==wanted and sum(vals)==Decimal(target))
                label="both" if all(truth) else "first_only" if truth[0] else "second_only" if truth[1] else "neither"
                self.assertEqual(x["classification"],label);counts[label]+=1
            self.assertEqual(answer["classification_counts"],counts)
if __name__=="__main__":unittest.main()
