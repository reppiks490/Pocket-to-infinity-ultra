import json
import pathlib
import random
import subprocess
import sys
import unittest
from portable_lattice.l09.capacity.capacity_audit import audit
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def row(id,a,b,w):return dict(id=id,start=a,end=b,weight=w)
def sample():return json.loads((HERE/'example.json').read_bytes())
class Tests(unittest.TestCase):
    def test_example(self):
        r=audit(**sample())
        self.assertEqual(r['durations'],dict(window=8,over=2,at=2,under=4,idle=2,empty=1,zero_weight_only=1))
        self.assertEqual(r['unit_time']['demand_inside'],'20')
        self.assertEqual(r['unit_time']['overload'],'4')
        self.assertEqual(r['unit_time']['unused_capacity'],'8')
        self.assertEqual(r['unit_time']['demand_raw'],'24')
        self.assertEqual(r['unit_time']['demand_outside'],'4')
    def test_oracle(self):
        rng=random.Random(20261231)
        for _ in range(100):
            rows=[]
            for i in range(rng.randrange(12)):
                a=rng.randrange(-4,10);b=rng.randrange(a,11)
                rows.append(row(str(i),a,b,rng.randrange(6)))
            cap=rng.randrange(8);r=audit([0,8],rows,cap)
            loads=[sum(x['weight'] for x in rows if x['start']<=t<x['end']) for t in range(8)]
            self.assertEqual(int(r['unit_time']['demand_inside']),sum(loads))
            self.assertEqual(int(r['unit_time']['overload']),sum(max(x-cap,0) for x in loads))
            self.assertEqual(int(r['unit_time']['unused_capacity']),sum(max(cap-x,0) for x in loads))
            self.assertEqual(r['durations']['over'],sum(x>cap for x in loads))
            self.assertEqual(r['durations']['at'],sum(x==cap for x in loads))
            self.assertEqual(r['durations']['under'],sum(x<cap for x in loads))
            self.assertEqual(r['durations']['idle'],sum(x==0 for x in loads))
    def test_untruncated_load(self):
        rows=[row(str(i),0,2,i+1) for i in range(20)]
        r=audit([0,2],rows,10)
        self.assertEqual(r['segments'][0]['load'],210)
        self.assertEqual(r['unweighted_ledger']['segments'][0]['omitted_active_ids'],12)
        self.assertEqual(r['unit_time']['overload'],'400')
    def test_zero_capacity(self):
        r=audit([0,3],[row('zero',1,2,0),row('one',2,3,1)],0)
        self.assertEqual(r['durations']['at'],2)
        self.assertEqual(r['durations']['idle'],2)
        self.assertEqual(r['durations']['empty'],1)
        self.assertEqual(r['durations']['zero_weight_only'],1)
        self.assertEqual(r['durations']['over'],1)
        self.assertEqual(r['unit_time']['unused_capacity'],'0')
    def test_touching_and_empty(self):
        r=audit([0,4],[row('left',0,2,1),row('right',2,4,1)],1)
        self.assertEqual([s['load'] for s in r['segments']],[1,1])
        self.assertEqual(r['durations']['at'],4)
        self.assertEqual(audit([2,2],[row('x',1,3,2)],1)['segments'],[])
    def test_big_exact(self):
        n=2**31-1
        r=audit([-2**31,n],[row('x',-2**31,n,n),row('y',-2**31,n,n)],n)
        self.assertEqual(r['unit_time']['demand_inside'],str(2*n*(2**32-1)))
        self.assertEqual(r['unit_time']['overload'],str(n*(2**32-1)))
    def test_permutation(self):
        q=sample();a=audit(**q);q['intervals'].reverse();self.assertEqual(audit(**q),a)
    def test_max_intervals_and_conservation(self):
        n=2**31-1
        rows=[row(str(i),0,8,n) for i in range(2000)]
        r=audit([0,8],rows,n)
        self.assertEqual(r['peak_load'],2000*n)
        self.assertTrue(all(r['conservation'].values()))
        self.assertEqual(r['unit_time']['overload'],str(1999*n*8))
        self.assertEqual(r['unweighted_ledger']['segments'][0]['omitted_active_ids'],1992)
        ex=audit(**sample())
        self.assertEqual(sum(int(x['inside_demand_unit_time']) for x in ex['interval_accounting']),20)
        self.assertEqual(sum(int(x['outside_demand_unit_time']) for x in ex['interval_accounting']),4)

    def test_invalid(self):
        for w,rows,c in (([0,2],[row('x',0,1,True)],1),([0,2],[row('x',0,1,-1)],1),
                         ([0,2],[row('x',0,1,1.0)],1),([0,2],[row('x',0,1,2**31)],1),
                         ([0,2],[],True),([0,2],[],2**31),([0,2],[row('x',1,0,1)],1),
                         ([0,2],[row('x',0,1,1)]*2,1),([0,2],[],0.1),
                         ([2,0],[],1),([0,2],[row(str(i),0,1,1) for i in range(2001)],1)):
            with self.assertRaises(ValueError):audit(w,rows,c)
    def cli(self,b):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l09.capacity.capacity_audit'],cwd=ROOT,input=b,capture_output=True)
    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))
    def test_bad_cli(self):
        for b in (b'{}',b'{"window":[],"window":[]}',b'{"x":NaN}',b'{"x":1.0}',b'\xff',b' '*1048577):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
