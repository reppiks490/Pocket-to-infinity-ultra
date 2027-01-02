"""Observed SQLite INTEGER counts must fit the actual selector domain."""
import json,unittest
import test_doctor_crosscounts as f
class NumericDomain(unittest.TestCase):
    evidence=f.DoctorCrossCounts.evidence
    render=f.DoctorCrossCounts.render
    def receipt(self,distinct,above):
        x=self.evidence();x.update(total=distinct,executable=distinct,references=0)
        x['registry'].update(record_distinct_valid_ids=distinct,record_valid_id_rows=distinct,
                             record_ids_above_numeric_lookup=above,numeric_lookup_max_ascii_digits=18)
        return x
    def test_impossible_below_limit_cardinality(self):
        x=self.receipt(10**18+1,0)
        self.assertIn('Numeric lookup: unknown',self.render(x))
        self.assertEqual(json.loads(self.render(x,args=())),x)
    def test_impossible_above_limit_cardinality(self):
        x=self.receipt(2**63-10**18+1,2**63-10**18+1)
        self.assertIn('Numeric lookup: unknown',self.render(x))
    def test_exact_domain_boundaries(self):
        for distinct,above in ((10**18,0),(2**63-10**18,2**63-10**18),(2**63-1,2**63-10**18)):
            x=self.receipt(distinct,above)
            self.assertIn(f'Numeric lookup (18 digits): {above} distinct record IDs above limit',self.render(x))
    def test_impossible_sqlite_count_is_not_summarized_as_valid(self):
        x=self.receipt(2**63,2**63-10**18)
        out=self.render(x)
        self.assertIn('Declared catalog: unknown',out);self.assertIn('Record IDs: unknown',out)
        self.assertIn('Registry identity: unknown',out);self.assertIn('Numeric lookup: unknown',out)
