"""Supplied-only summaries cannot project an unqualified candidate as usable."""
import copy,unittest
from unittest.mock import patch
import review_workflow as w
from test_review_workflow import fixture
class SummaryIdentity(unittest.TestCase):
    def test_invalid_plan_clears_advisory_candidate(self):
        r=w.review(**fixture());bad=copy.deepcopy(r)
        bad['plan']['execution_authorized']=True
        s=w.summary(bad)
        self.assertIn('Candidate ID (advisory): none',s)
        self.assertIn('Plan: none',s)
    def test_nonordinary_labels_and_keys_refused(self):
        class Key(str):pass
        r=w.review(**fixture())
        for bad in (dict(r,status=Key('PLAN_ONLY')),{Key(k) if k=='status' else k:v for k,v in r.items()},dict(r,plan=dict(r['plan'],mode=Key('plan')))):
            with self.subTest():
                s=w.summary(bad);self.assertIn('Plan: none',s);self.assertIn('Candidate ID (advisory): none',s)
    def test_nonordinary_expected_pin_key_refuses_before_discovery(self):
        class Key(str):pass
        f=fixture();f['expected_pins']={Key(k) if k=='descriptor_sha256' else k:v for k,v in f['expected_pins'].items()}
        with patch.object(w.intent,'prepare',wraps=w.intent.prepare) as prepare:
            r=w.review(**f);self.assertEqual(r['reason'],'INVALID_SYNTHETIC_INPUT');prepare.assert_not_called()
