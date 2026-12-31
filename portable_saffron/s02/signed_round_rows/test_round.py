import itertools,json,subprocess,sys,unittest
from fractions import Fraction as F
from pathlib import Path
root=Path(__file__).parent
def call(data):
    return subprocess.run([sys.executable,"-B",str(root/"round_rows.py")],input=json.dumps(data).encode(),capture_output=True,timeout=5)
def req(vals,scale=0,mode="half_even"):
    return {"scale":scale,"mode":mode,"rows":[{"id":f"R{i}","value":v} for i,v in enumerate(vals)]}
def oracle(vals,scale,mode):
    q=[F(v)*10**scale for v in vals];z=sum(q)
    if mode=="half_even":target=round(z)
    else:target=(1 if z>=0 else -1)*int(abs(z)+F(1,2))
    choices=[tuple(set([x.__floor__(),x.__ceil__()])) for x in q]
    candidates=[x for x in itertools.product(*choices) if sum(x)==target]
    return target,min(candidates,key=lambda x:(sum((a-b)**2 for a,b in zip(x,q)),tuple(-k for k in x)))
class Test(unittest.TestCase):
    def check(self,vals,scale,mode):
        p=call(req(vals,scale,mode));self.assertEqual(p.returncode,0,p.stderr)
        d=json.loads(p.stdout);target,expected=oracle(vals,scale,mode)
        self.assertIn("rounded_total_units",d)
        self.assertEqual(d["rounded_total_units"],target)
        self.assertEqual([x["allocated_units"] for x in d["rows"]],list(expected))
        self.assertEqual(sum(x["allocated_units"] for x in d["rows"]),target)
        self.assertEqual([x["input"] for x in d["rows"]],vals)
        self.assertEqual([F(x["rounded_value"])*10**scale for x in d["rows"]],list(expected))
    def test_signed_ties(self):
        for mode in ("half_even","half_away"):
            for xs in (["0.5","0.5","0.5"],["-0.5","-0.5","-0.5"],["-0.5","0.5"],["-1.005","2.005","0.004"]):
                self.check(xs,2 if len(xs[0])>4 else 0,mode)
    def test_exhaustive_oracle(self):
        for mode in ("half_even","half_away"):
            for xs in itertools.product(["-0.9","-0.5","0.1","0.5"],repeat=3):
                self.check(list(xs),0,mode)
    def test_refusal(self):
        bad=[req(["-0.1"],7),req(["1e-3"]),req(["01"]),req(["1.000000001"]),req([]),req(["1"],mode="floor"),{"scale":0,"mode":"half_even","rows":[{"id":"X","value":"1"},{"id":"X","value":"2"}]}]
        for b in bad:
            p=call(b);self.assertEqual((p.returncode,p.stdout),(2,b""))
    def test_max(self):
        vals=["999999999999.99999999"]*256+["-999999999999.99999999"]*256
        p=call(req(vals,6));self.assertEqual(p.returncode,0,p.stderr)
        d=json.loads(p.stdout);self.assertEqual(d["rounded_total_units"],0)
        self.assertEqual(len(d["rows"]),512);self.assertEqual(sum(x["allocated_units"] for x in d["rows"]),0)
        self.assertEqual(p.stdout,call(req(vals,6)).stdout)
if __name__=="__main__":unittest.main()
