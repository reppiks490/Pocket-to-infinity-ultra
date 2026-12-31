import json,sys,subprocess,pathlib,unittest,random
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("quantity_identity.py").read_text()
def cli(req=None,raw=None):
    r=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=8)
    return r.returncode,json.loads(r.stdout)
def row(k,u,q,p,a):return {"key":k,"unit":u,"quantity":q,"unit_price":p,"amount":a}
def req(rows,rounding="half_even",scale=2):
    return {"rows":rows,"rounding":rounding,"amount_scale":scale,"value_unit":"credits"}
def fmt(n,places):
    sign="-" if n<0 else "";v=abs(n);q,r=divmod(v,10**places)
    return sign+str(q)+(f".{r:0{places}d}" if places else "")
def oracle(n,d,mode):
    q,r=divmod(abs(n),d);q+=2*r>d or (2*r==d and (mode=="half_up" or q%2==1))
    return -q if n<0 else q
class Test(unittest.TestCase):
    def test_fixed(self):
        a=req([row(["x"],"kg","2","1.25","2.50"),row(["x"],"kg","-1","1.25","-1.25"),row(["x"],"kg","0","99","0"),row(["x"],"kg","0","2","1.00")])
        rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["status"],"review_required");self.assertEqual([x["status"] for x in o["rows"]],["match","match","match","mismatch"]);self.assertTrue(o["rows"][2]["zero_quantity"]);self.assertFalse(o["rows"][0]["zero_quantity"])
        g=o["groups"][0];self.assertEqual(g["quantity_total"],"1.000000");self.assertEqual(g["declared_amount_total"],"2.25");self.assertEqual(g["expected_amount_total"],"1.25");self.assertEqual(g["amount_delta"],"1.00")
        rc,o=cli(req([row(["x"],"kg","1","1","2"),row(["x"],"kg","1","1","0")]))
        self.assertEqual(rc,0);self.assertEqual(o["status"],"review_required");self.assertEqual(o["groups"][0]["amount_delta"],"0.00");self.assertEqual(o["groups"][0]["mismatch_indices"],[0,1])
    def test_oracles(self):
        r=random.Random(1150)
        for mode in ("half_even","half_up"):
            for scale in range(7):
                rows=[];expected=[];qsum=0;prod=0
                for i in range(20):
                    q=r.randrange(-10**6,10**6);p=r.randrange(0,10**6);qsum+=q;prod+=q*p
                    # Inputs three decimal digits, product six places.
                    e=oracle(q*p,10**(6-scale),mode);expected.append(e)
                    rows.append(row(["i"],"kg",fmt(q,3),fmt(p,3),fmt(e,scale)))
                rc,o=cli(req(rows,mode,scale));self.assertEqual(rc,0);self.assertEqual(o["status"],"pass")
                self.assertEqual([x["expected_amount"] for x in o["rows"]],[fmt(v,scale) for v in expected])
                g=o["groups"][0];self.assertEqual(g["quantity_total"],fmt(qsum*1000,6));self.assertEqual(g["expected_amount_total"],fmt(sum(expected),scale));self.assertEqual(g["rounded_aggregate_product"],fmt(oracle(prod,10**(6-scale),mode),scale))
    def test_ties(self):
        for mode,want in [("half_even",["0.00","0.02","0.00","-0.02"]),("half_up",["0.01","0.02","-0.01","-0.02"])]:
            rows=[row(["x"],"kg",q,"1",v) for q,v in zip(["0.005","0.015","-0.005","-0.015"],want)]
            rc,o=cli(req(rows,mode));self.assertEqual(rc,0);self.assertEqual(o["status"],"pass");self.assertEqual([x["expected_amount"] for x in o["rows"]],want)
    def test_units_and_types(self):
        keys=[None,True,1,"1",False,0,"0"]
        rows=[row([k],"kg","1","1","1") for k in keys]+[row([True],"g","1000","0","0")]
        rc,o=cli(req(rows));self.assertEqual(rc,0);self.assertEqual(o["status"],"review_required");self.assertEqual(len(o["groups"]),8);self.assertEqual(o["mixed_unit_items"],[{"key":[True],"units":["kg","g"],"quantity_total":None}])
    def test_rounding_scope(self):
        rc,o=cli(req([row(["x"],"kg","0.005","1","0"),row(["x"],"kg","0.005","1","0")]))
        self.assertEqual(rc,0);self.assertEqual(o["status"],"pass");g=o["groups"][0];self.assertEqual(g["rounding_scope_delta"],"0.01");self.assertEqual(g["amount_delta"],"0.00")
    def test_bounds_and_refusals(self):
        r=row(["x"],"kg","999999999.999999","999999999.999999","999999999999998000.00")
        rc,o=cli(req([r]*512));self.assertEqual(rc,0);self.assertEqual(len(o["rows"]),512)
        for update in [{"quantity":1},{"quantity":"1e2"},{"quantity":"0.0000001"},{"quantity":"1000000000"},{"unit_price":"-1"},{"unit_price":True},{"amount":"1.001"},{"key":[{}]},{"unit":" kg"},{"unit":""}]:
            a=req([{**row(["x"],"kg","1","1","1"),**update}]);self.assertEqual(cli(a),(2,{"error":"invalid_request"}))
        for a in [req([]),req([r]*513),{**req([r]),"amount_scale":True},{**req([r]),"rounding":"guess"},{**req([r]),"value_unit":"bad unit"}]:
            self.assertEqual(cli(a),(2,{"error":"invalid_request"}))
        self.assertEqual(cli(raw=b'{"rows":[],"rows":[]}'),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
