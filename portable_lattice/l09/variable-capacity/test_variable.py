import unittest, random, json, subprocess, sys
from pathlib import Path
from portable_lattice.l09.capacity.capacity_audit import audit as constant
from variable import audit
P=Path(__file__).parent
def invoke(raw):
    return subprocess.run([sys.executable,'-B',str(P/'variable.py')],input=raw,capture_output=True)
class VariableTests(unittest.TestCase):
    def test_oracle(self):
        rng=random.Random(78)
        for _ in range(150):
            a=[dict(id=str(i),start=x,end=y,weight=rng.randrange(5)) for i in range(8) for x,y in [sorted((rng.randrange(-4,12),rng.randrange(-4,12)))]]
            s=[dict(start=i,end=i+1,capacity=rng.randrange(6)) for i in range(8) if rng.randrange(2)]
            r=audit([0,8],a,s); d=dict(known=0,unknown=0,over=0,at=0,under=0,idle=0,empty=0,zero_weight_only=0)
            u=dict(known_demand=0,unknown_demand=0,capacity=0,overload=0,unused=0)
            for i in range(8):
                active=[x for x in a if x['start']<=i<x['end']]; load=sum(x['weight'] for x in active); cap=next((x['capacity'] for x in s if x['start']==i),None)
                d['idle']+=load==0; d['empty']+=not active;d['zero_weight_only']+=bool(active) and load==0
                if cap is None:d['unknown']+=1;u['unknown_demand']+=load
                else:
                    d['known']+=1;d['over' if load>cap else 'at' if load==cap else 'under']+=1
                    u['known_demand']+=load;u['capacity']+=cap;u['overload']+=max(0,load-cap);u['unused']+=max(0,cap-load)
            self.assertEqual({k:r['durations'][k] for k in d},d)
            self.assertEqual({k:int(r['unit_time'][k]) for k in u},u)
            self.assertTrue(all(r['conservation'].values()))
    def test_constant(self):
        rng=random.Random(33)
        for _ in range(80):
            a=[dict(id=str(i),start=x,end=y,weight=rng.randrange(5)) for i in range(8) for x,y in [sorted((rng.randrange(-4,12),rng.randrange(-4,12)))]]
            c=rng.randrange(5); b=constant([0,8],a,c);r=audit([0,8],a,[dict(start=0,end=8,capacity=c)])
            self.assertEqual(r['peak_load'],b['peak_load'])
            for k in ('over','at','under','idle','empty','zero_weight_only'):self.assertEqual(r['durations'][k],b['durations'][k])
            for k,v in [('demand_raw','demand_raw'),('demand_inside','demand_inside'),('demand_outside','demand_outside'),('capacity','capacity'),('overload','overload'),('unused','unused_capacity')]:self.assertEqual(r['unit_time'][k],b['unit_time'][v])
            self.assertEqual(r['interval_accounting'],b['interval_accounting'])
    def test_huge_and_empty(self):
        n=2147483647; a=[dict(id='a',start=-n,end=n,weight=n),dict(id='b',start=-n,end=n,weight=n)]
        r=audit([-n,n],a,[dict(start=-n,end=0,capacity=n)])
        self.assertEqual(r['unit_time']['known_demand'],str(2*n*n)); self.assertEqual(r['unit_time']['unknown_demand'],str(2*n*n))
        self.assertEqual(r['unit_time']['overload'],str(n*n))
        self.assertEqual(audit([0,0],[],[])['segments'],[])
    def test_invalid(self):
        for req in [dict(window=[0,8],intervals=[],schedule=s) for s in [
            [dict(start=0,end=3,capacity=0),dict(start=2,end=6,capacity=1)],
            [dict(start=-1,end=1,capacity=0)], [dict(start=2,end=2,capacity=0)],
            [dict(start=4,end=2,capacity=0)], [dict(start=0,end=2,capacity=True)],
            [dict(start=0,end=2,capacity=-1)], [dict(start=0,end=2,capacity=2**31)], [dict(start=0,end=2,capacity=0,extra=1)], [{}], None]]:
            p=invoke(json.dumps(req).encode());self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
        for raw in [b'{"window":[0,1],"window":[0,2],"intervals":[],"schedule":[]}',b'{"window":[0,1],"intervals":[],"schedule":[{"start":0,"end":1,"capacity":0e0}]}',b'{}',b'\xff']:
            p=invoke(raw); self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b'')
    def test_example(self):
        p=invoke((P/'example.json').read_bytes());self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,(P/'example.expected.json').read_bytes())
if __name__=='__main__':unittest.main()
