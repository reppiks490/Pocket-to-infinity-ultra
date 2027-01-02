"""Aggregate record budget must constrain per-stage materialization."""
import unittest
from unittest.mock import patch
import registry_version_audit as m
import test_registry_identity_crosswalk as f
class HistoryEarlyCap(unittest.TestCase):
    setUp=f.IdentityCrosswalk.setUp
    stage=f.IdentityCrosswalk.stage
    def test_budget_exhausted_refuses_before_later_identity_validation_and_digest(self):
        a=self.stage([(1,'local','alpha')])
        b=self.stage([(i,'local','beta'+str(i)) for i in range(1,50)])
        with patch.object(m,'MAX_HISTORY_RECORDS',1),patch.object(m,'valid_identity',wraps=m.valid_identity) as identity,patch.object(m,'digest_snapshot',wraps=m.digest_snapshot) as digest:
            with self.assertRaises(m.AuditRefusal):m.compare_history([a,b])
            self.assertEqual(identity.call_count,2)
            self.assertEqual(digest.call_count,1)
    def test_exact_remaining_cap_accepts_and_empty_observation_after_cap(self):
        a=self.stage([(1,'local','alpha')]);b=self.stage([(1,'local','alpha')]);c=self.stage([])
        with patch.object(m,'MAX_HISTORY_RECORDS',2):
            receipt=m.compare_history([a,b,c])
            self.assertEqual([r['records'] for r in receipt['snapshots']],[1,1,0])
            self.assertFalse(receipt['cross_snapshot_invocation_authorized'])
    def test_direct_limit_validation_precedes_snapshot(self):
        for invalid in (True,-1,1.2,m.MAX_RECORDS+1):
            with patch.object(m,'snapshot',side_effect=AssertionError('must not open')) as s:
                with self.assertRaises(m.AuditRefusal):m.read_copy(self.root/'never',record_limit=invalid)
                s.assert_not_called()
