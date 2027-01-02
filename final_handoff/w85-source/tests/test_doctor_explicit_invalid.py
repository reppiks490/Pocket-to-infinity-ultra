"""Do not treat explicit contradictory evidence as legacy absence."""
import contextlib,io,sys,unittest
from unittest.mock import patch
import pocket
import test_doctor_crosscounts as f
class ExplicitInvalid(unittest.TestCase):
    evidence=f.DoctorCrossCounts.evidence
    render=f.DoctorCrossCounts.render
    def test_bad_explicit_total_does_not_fall_back_to_legacy(self):
        for total in (None,True,'4',-1):
            x=self.evidence();x['total']=total
            # Legacy identity receipt without base counters is still not
            # compatible with an explicitly invalid total.
            for k in tuple(x['registry']):
                if k.startswith('record_'):del x['registry'][k]
            out=self.render(x);self.assertIn('Registry identity: unknown',out);self.assertIn('Matched smoke paths: unknown',out)
        x=self.evidence();del x['total']
        for k in tuple(x['registry']):
            if k.startswith('record_'):del x['registry'][k]
        self.assertIn('Registry identity: 4 matched',self.render(x))
    def test_nonzero_valid_rows_require_at_least_one_distinct_id(self):
        x=self.evidence();x['registry'].update(record_distinct_valid_ids=0,record_duplicate_surplus_rows=4)
        self.assertIn('Record IDs: unknown',self.render(x));self.assertIn('Registry identity: unknown',self.render(x))
    def test_explicit_evidence_caps_smoke_but_absent_legacy_stays(self):
        x=self.evidence();r=x['registry'];r['distinct_valid_smoke_paths']=1
        for malformed in (None,True,'0',5):
            r['metadata_invalid_rows']=malformed;self.assertIn('Matched smoke paths: unknown',self.render(x))
        del r['metadata_invalid_rows'];self.assertIn('Matched smoke paths: 1',self.render(x))
        r['metadata_invalid_rows']=0
        for classes in ({'metadata_only':4},{'declared_active':1,'metadata_only':1},{'declared_active':True,'metadata_only':3},None):
            r['classes']=classes;self.assertIn('Matched smoke paths: unknown',self.render(x))
        r['classes']={'declared_active':1,'metadata_only':3};self.assertIn('Matched smoke paths: 1',self.render(x))
        r['distinct_valid_smoke_paths']=2;self.assertIn('Matched smoke paths: unknown',self.render(x))
