"""Join exact matched-ID grammar bounds with independent row count evidence."""
import itertools,unittest
import pocket
import test_doctor_crosscounts as f

class JointNumericBounds(unittest.TestCase):
    evidence=f.DoctorCrossCounts.evidence
    render=f.DoctorCrossCounts.render
    def test_exhaustive_nested_subset_oracle(self):
        # Each row: unmatched, matched outside grammar, or matched inside;
        # independently active/inactive and metadata-valid/invalid.
        for n in range(5):
            exact={}
            for assignment in itertools.product(range(12),repeat=n):
                m=sum(x//4!=0 for x in assignment);q=sum(x//4==2 for x in assignment)
                a=sum(x%4>=2 for x in assignment);v=sum(x%2 for x in assignment)
                actual=sum(x==11 for x in assignment)
                key=(m,q,a,v);lo,hi=exact.get(key,(n,0));exact[key]=(min(lo,actual),max(hi,actual))
            for m in range(n+1):
                for a,v in itertools.product(range(n+1),repeat=2):
                    for l in range(m+1):
                        for h in range(l,m+1):
                            extrema=[exact[m,q,a,v] for q in range(l,h+1)]
                            self.assertEqual(pocket.joint_numeric_overlap_bounds(n,a,m,v,(l,h)),(min(x[0] for x in extrema),max(x[1] for x in extrema)))
    def test_operator_summary_combines_only_verified_marginals(self):
        x=self.evidence();r=x['registry'];r.update(record_ids_above_numeric_lookup=2,numeric_lookup_max_ascii_digits=18,classes={'declared_active':3,'metadata_only':1},metadata_invalid_rows=1)
        self.assertIn('Active matched metadata-valid IDs within numeric grammar: 1–2 (aggregate bounds only)',self.render(x))
        del r['record_ids_above_numeric_lookup']
        self.assertIn('Active matched metadata-valid IDs within numeric grammar: unknown',self.render(x))
    def test_invalid_range_or_type_refuses(self):
        for b in ((3,2),(0,4),(True,2),None,[0,2]):
            self.assertIsNone(pocket.joint_numeric_overlap_bounds(4,3,3,2,b))
