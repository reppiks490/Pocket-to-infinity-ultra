"""Cumulative retained identity bytes are bounded across snapshots."""
import unittest
from unittest.mock import patch
import registry_version_audit as m
import test_registry_identity_crosswalk as fixtures
class IdentityWorkBudget(unittest.TestCase):
    setUp=fixtures.IdentityCrosswalk.setUp
    stage=fixtures.IdentityCrosswalk.stage
    def test_aggregate_utf8_bytes_exact_and_over(self):
        # 5 ASCII kind bytes + 2 UTF-8 name bytes each
        a=self.stage([(1,'local','é')]);b=self.stage([(1,'local','é')])
        with patch.object(m,'MAX_HISTORY_IDENTITY_BYTES',13,create=True),patch.object(m,'digest_snapshot',wraps=m.digest_snapshot) as digest:
            with self.assertRaises(m.AuditRefusal):m.compare_history([a,b])
            self.assertEqual(digest.call_count,1)
        with patch.object(m,'MAX_HISTORY_IDENTITY_BYTES',14,create=True):
            self.assertEqual(m.compare_history([a,b])['status'],'OBSERVED_BINDINGS_CONTINUOUS')
    def test_direct_pair_shares_budget(self):
        a=self.stage([(1,'local','é')]);b=self.stage([(1,'local','é')])
        with patch.object(m,'MAX_HISTORY_IDENTITY_BYTES',13,create=True):
            with self.assertRaises(m.AuditRefusal):m.compare(a,b)
        with patch.object(m,'MAX_HISTORY_IDENTITY_BYTES',14,create=True):
            self.assertEqual(m.compare(a,b)['status'],'PREVIOUS_NUMERIC_BINDINGS_PRESERVED')
    def test_empty_stage_at_exhausted_budget(self):
        a=self.stage([(1,'local','é')]);b=self.stage([])
        with patch.object(m,'MAX_HISTORY_IDENTITY_BYTES',7,create=True):
            r=m.compare_history([a,b])
        self.assertEqual([x['records'] for x in r['snapshots']],[1,0])
        self.assertFalse(r['cross_snapshot_invocation_authorized'])
