"""Inspected distinct paths are a lower bound on supporting rows, not execution."""
import itertools,unittest
import pocket
import test_doctor_crosscounts as fixture

class InspectionConstrainedBounds(unittest.TestCase):
    evidence=fixture.DoctorCrossCounts.evidence
    render=fixture.DoctorCrossCounts.render
    def test_independent_oracle_with_distinct_path_lower_bound(self):
        for n in range(5):
            exact={}
            for assignment in itertools.product(range(12),repeat=n):
                m=sum(x//4!=0 for x in assignment);q=sum(x//4==2 for x in assignment)
                a=sum(x%4>=2 for x in assignment);v=sum(x%2 for x in assignment)
                support=sum(x in (7,11) for x in assignment)
                actual=sum(x==11 for x in assignment)
                # Any 0..support distinct inspected paths are feasible, even
                # if other supporting rows failed inspection or share paths.
                for p in range(support+1):
                    key=(m,q,a,v,p)
                    lo,hi=exact.get(key,(n,0));exact[key]=(min(lo,actual),max(hi,actual))
            for (m,q,a,v,p),expected in exact.items():
                self.assertEqual(pocket.joint_numeric_overlap_bounds(n,a,m,v,(q,q),inspected_paths=p),expected)
            for m,a,v,p in {(m,a,v,p) for m,q,a,v,p in exact}:
                for l in range(m+1):
                    for h in range(l,m+1):
                        extrema=[exact[m,q,a,v,p] for q in range(l,h+1) if (m,q,a,v,p) in exact]
                        expected=(min(x[0] for x in extrema),max(x[1] for x in extrema)) if extrema else None
                        self.assertEqual(pocket.joint_numeric_overlap_bounds(n,a,m,v,(l,h),inspected_paths=p),expected)
    def test_summary_tightened_only_when_inspection_is_coherent(self):
        x=self.evidence();r=x['registry'];r.update(record_ids_above_numeric_lookup=2,numeric_lookup_max_ascii_digits=18,classes={'declared_active':3,'metadata_only':1},metadata_invalid_rows=1)
        out=self.render(x)
        self.assertIn('Active matched metadata-valid rows: 3–3',out)
        self.assertIn('Active matched metadata-valid IDs within numeric grammar: 1–2',out)
        r['dispatched']=1
        out=self.render(x)
        self.assertIn('Matched smoke paths: unknown',out)
        self.assertIn('Active matched metadata-valid rows: 2–3',out)
        self.assertIn('Active matched metadata-valid IDs within numeric grammar: 0–2',out)
    def test_invalid_inspection_count_refused(self):
        for p in (True,-1,4,None):
            with self.subTest(p=p):
                self.assertIsNone(pocket.active_overlap_bounds(4,3,3,3,inspected_paths=p))
