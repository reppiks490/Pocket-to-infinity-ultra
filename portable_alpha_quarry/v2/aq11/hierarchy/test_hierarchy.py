import sys,json,unittest,random,subprocess,pathlib
if "SOURCE" not in globals():
    SOURCE=pathlib.Path(__file__).with_name("hierarchy.py").read_text()
    PIN=pathlib.Path(__file__).with_name("controls.py").read_text()
def cli(req=None,raw=None,pin=PIN):
    r=subprocess.run([sys.executable,"-I","-B","-c","PIN="+repr(pin)+"\n"+SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=5)
    return r.returncode,json.loads(r.stdout)
def rq(rows,children,parents,mode="aggregate",rounding="half_even",scale=2):
    return {"source":[{"key":k,"amount":v} for k,v in rows],"child_controls":[{"key":k,"total":v} for k,v in children],"parent_controls":[{"key":k,"total":v} for k,v in parents],"parent_length":1,"child_length":2,"scale":scale,"rounding":rounding,"round_at":mode}
def rnd(n,mode):
    sign=-1 if n<0 else 1
    q,r=divmod(abs(n),10)
    return sign*(q+(r>5 or (r==5 and (mode=="half_up" or q%2))))
def fmt(n,places):
    return ("-" if n<0 else "")+str(abs(n)//10**places)+"."+str(abs(n)%10**places).zfill(places)
class Test(unittest.TestCase):
    def test_drift(self):
        a=rq([(["p","a"],"0.005"),(["p","b"],"0.005")],[(["p","a"],"0.00"),(["p","b"],"0.00")],[(["p"],"0.01")])
        rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["status"],"pass");x=o["rollups"][0];self.assertEqual(x["status"],"rounding_scope_drift");self.assertEqual(x["delta"],"0.01")
        a["round_at"]="per_row";a["parent_controls"][0]["total"]="0.00"
        self.assertEqual(cli(a)[1]["rollups"][0]["status"],"match")
    def test_oracles(self):
        r=random.Random(11); n=0
        for rounding in ("half_even","half_up"):
            for mode in ("aggregate","per_row"):
                for _ in range(12):
                    groups=[[r.randrange(-200,201) for _ in range(5)] for j in range(3)]
                    vals=[rnd(sum(g),rounding) if mode=="aggregate" else sum(rnd(v,rounding) for v in g) for g in groups]
                    parent=rnd(sum(map(sum,groups)),rounding) if mode=="aggregate" else sum(vals)
                    a=rq([(["p",j],fmt(v,3)) for j,g in enumerate(groups) for v in g],[(["p",j],fmt(v,2)) for j,v in enumerate(vals)],[(["p"],fmt(parent,2))],mode,rounding)
                    rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["status"],"pass")
                    x=o["rollups"][0];self.assertEqual(x["delta"],fmt(parent-sum(vals),2));self.assertEqual(x["status"],"match" if parent==sum(vals) else "rounding_scope_drift");n+=1
        self.assertEqual(n,48)
    def test_typed(self):
        keys=[None,True,1,"1",False,0,"0"]
        a=rq([([k,k],"1.00") for k in keys],[([k,k],"1.00") for k in keys],[([k],"1.00") for k in keys])
        rc,o=cli(a);self.assertEqual(rc,0);self.assertEqual(o["status"],"pass");self.assertEqual(len(o["rollups"]),7)
    def test_blockers(self):
        src=[(["p","a"],"1.00"),(["p","b"],"2.00")]
        for c,p in [([],[(["p"],"3")]),([(["p","a"],"1"),(["p","b"],"2")],[]),([(["p","a"],"1"),(["p","a"],"1"),(["p","b"],"2")],[(["p"],"3")]),([(["p","a"],"0"),(["p","b"],"2")],[(["p"],"3")]),([(["p","a"],"1"),(["p","b"],"2")],[(["p"],"2")])]:
            rc,o=cli(rq(src,c,p));self.assertEqual(rc,0);self.assertEqual(o["status"],"fail");self.assertEqual(o["rollups"][0]["status"],"unresolved_control_exception")
        rc,o=cli(rq([],[(["p","a"],"1")],[]));self.assertEqual(rc,0);self.assertEqual(o["status"],"fail");self.assertIsNone(o["rollups"][0]["delta"])
    def test_bounds_refusal(self):
        a=rq([(["p","a"],"1")]*512,[(["p","a"],"512")],[(["p"],"512")]);self.assertEqual(cli(a)[1]["status"],"pass")
        for update in [{"source":a["source"]+[a["source"][0]]},{"parent_length":2},{"child_length":9},{"parent_length":True},{"child_controls":[{"key":["p"],"total":"1"}]},{"source":[{"key":["p","a"],"amount":1}]},{"scale":7},{"round_at":"guess"},{"parent_controls":[{"key":["p"],"total":"0.001"}]},{"source":[{"key":[{},1],"amount":"1"}]}]:
            self.assertEqual(cli({**a,**update}),(2,{"error":"invalid_request"}))
        self.assertEqual(cli(raw=b'{"x":1,"x":2}'),(2,{"error":"invalid_request"}))
        self.assertEqual(cli(rq([],[],[])),(2,{"error":"invalid_request"}))
    def test_pin(self):
        self.assertEqual(cli(rq([(["p","a"],"1")],[],[]),pin=PIN+"\n# tamper"),(2,{"error":"dependency_integrity"}))
if __name__=="__main__":unittest.main()
