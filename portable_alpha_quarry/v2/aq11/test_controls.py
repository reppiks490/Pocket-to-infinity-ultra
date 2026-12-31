import json,pathlib,random,subprocess,sys,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("controls.py").read_text()
def cli(r):
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=r if isinstance(r,bytes) else json.dumps(r).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    return p.returncode,json.loads(p.stdout)
def src(k,v):return {"key":k,"amount":v}
def ctl(k,v):return {"key":k,"total":v}
def req(s,c,at="aggregate",rounding="half_even",scale=2):return {"source":s,"controls":c,"scale":scale,"rounding":rounding,"round_at":at}
def round_units(v,mode):
    # Integers in thousandths, convert to cents with an independent division oracle.
    q,r=divmod(abs(v),10)
    if r>5 or (r==5 and (mode=="half_up" or q%2)):q+=1
    return -q if v<0 else q
def fmt(v,d):
    return ("-" if v<0 else "")+str(abs(v)//10**d)+"."+str(abs(v)%10**d).zfill(d)
class Tests(unittest.TestCase):
    def test_exact_decimal(self):
        p,o=cli(req([src(["stock"],"0.1"),src(["stock"],"0.2")],[ctl(["stock"],"0.30")]))
        self.assertEqual(p,0);self.assertEqual(o["status"],"pass");self.assertEqual(o["groups"][0]["actual"],"0.30");self.assertEqual(o["groups"][0]["delta"],"0.00");self.assertEqual(o["groups"][0]["source_indices"],[0,1])
    def test_typed(self):
        keys=[[True],[1],["1"],[None],[False],[0],[""]]
        p,o=cli(req([src(k,"1") for k in keys],[ctl(k,"1") for k in reversed(keys)]))
        self.assertEqual(p,0);self.assertEqual(len(o["groups"]),7);self.assertEqual([g["controls"][0]["index"] for g in o["groups"]],list(reversed(range(7))))
    def test_fail_witnesses(self):
        p,o=cli(req([src(["a"],"2"),src(["b"],"1"),src(["d"],"1")],[ctl(["a"],"3"),ctl(["b"],"1"),ctl(["b"],"1"),ctl(["c"],"0")]))
        self.assertEqual(p,0);self.assertEqual(o["status"],"fail");self.assertEqual(o["failed_groups"],4)
        g={x["key"][0]:x for x in o["groups"]}
        self.assertEqual(g["a"]["delta"],"-1.00");self.assertEqual(g["b"]["issues"],["duplicate_control"]);self.assertEqual(g["b"]["controls"],[{"index":1,"total":"1.00"},{"index":2,"total":"1.00"}]);self.assertEqual(g["c"]["issues"],["missing_source"]);self.assertIsNone(g["c"]["actual"]);self.assertEqual(g["d"]["issues"],["missing_control"])
    def test_rounding_policy(self):
        s=[src([1],"0.005"),src([1],"0.005")]
        for at,mode,want in [("aggregate","half_even","0.01"),("per_row","half_even","0.00"),("per_row","half_up","0.02")]:
            p,o=cli(req(s,[ctl([1],want)],at,mode));self.assertEqual(p,0);self.assertEqual(o["status"],"pass")
        p,o=cli(req([src([1],"-0.005")],[ctl([1],"-0.01")],"aggregate","half_up"));self.assertEqual(o["status"],"pass")
    def test_random_arithmetic(self):
        rnd=random.Random(20261231)
        for mode in ("half_even","half_up"):
            for at in ("aggregate","per_row"):
                s=[];c=[]
                for group in range(40):
                    vv=[rnd.randint(-100,100) for _ in range(rnd.randint(1,5))]
                    expected=round_units(sum(vv),mode) if at=="aggregate" else sum(round_units(v,mode) for v in vv)
                    s.extend(src([group],fmt(v,3)) for v in vv);c.append(ctl([group],fmt(expected,2)))
                p,o=cli(req(s,c,at,mode));self.assertEqual(p,0);self.assertEqual(o["status"],"pass");self.assertEqual(len(o["groups"]),40)
    def test_boundary(self):
        p,o=cli(req([src([0],"999999999999.99999999")]*512,[ctl([0],"511999999999999.999995")],scale=6));self.assertEqual(p,0);self.assertEqual(o["groups"][0]["actual"],"511999999999999.999995");self.assertEqual(o["status"],"pass")
        p,o=cli(req([src([0],"999999999999.99999999")]*512,[ctl([0],"512000000000000.000000")],at="per_row",scale=6));self.assertEqual(p,0);self.assertEqual(o["groups"][0]["actual"],"512000000000000.000000");self.assertEqual(o["status"],"pass")
        p,o=cli(req([src([0],"1.5")],[ctl([0],"2")],scale=0));self.assertEqual(o["status"],"pass")
    def test_refusal(self):
        bad=[{},req([],[]),req([src([1.0],"1")],[]),req([src([1],"1e2")],[]),req([src([1],1)],[]),req([src([1],"1")],[ctl([1],"1.001")]),req([src([1],"1"),src([1,2],"2")],[]),req([src([1],"1")]*513,[]),req([src([1],"1")],[],scale=True),req([src([1],"1")],[],rounding=[]),req([src([1],"1")],[],at="other"),req([src([1],"1000000000000")],[]),req([src([1],"1")],[ctl([1],"1000000000000000")]),b'{"source":[],"source":[]}',b' '*262145]
        for r in bad:
            with self.subTest(r=str(r)[:70]):self.assertEqual(cli(r),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
