"""Exact marginal repair-blocker ranges with a coherent lower support witness."""
import itertools,unittest
import pocket
import test_doctor_crosscounts as fixture
class ActiveBlockerPartition(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_exhaustive_four_cell_oracle(self):
        for n in range(6):
            exact={}
            for assignment in itertools.product(range(8),repeat=n):
                a=sum(x&4!=0 for x in assignment);m=sum(x&2!=0 for x in assignment);v=sum(x&1!=0 for x in assignment)
                cells=[assignment.count(i) for i in (7,6,5,4)]
                for p in range(cells[0]+1):
                    key=(n,a,m,v,p)
                    prev=exact.get(key,[(n,0)]*4)
                    exact[key]=[(min(lo,c),max(hi,c))for (lo,hi),c in zip(prev,cells)]
            for (n,a,m,v,p),bounds in exact.items():
                r=pocket.active_blocker_partition_bounds(n,a,m,v,inspected_paths=p)
                self.assertEqual(list(r.values()),bounds)
    def test_malformed_and_impossible_witness(self):
        for args in ((4,3,3,2,3),(3,4,2,2,0),(4,3,True,2,0),(4,3,3,2,False)):
            n,a,m,v,p=args
            self.assertIsNone(pocket.active_blocker_partition_bounds(n,a,m,v,inspected_paths=p))
    def test_operator_receipt_and_unknown_controls(self):
        x=self.evidence();r=x['registry'];r.update(classes={'declared_active':3,'metadata_only':1},metadata_invalid_rows=1,distinct_valid_smoke_paths=3)
        out=self.render(x)
        self.assertIn('Active blocker ranges: identity only 0–0; metadata only 0–0; both 0–0',out)
        r['dispatched']=1
        out=self.render(x);self.assertIn('Active blocker ranges: identity only 0–0; metadata only 0–1; both 0–0',out)
        del r['classes']
        self.assertIn('Active blocker ranges: unknown',self.render(x))
