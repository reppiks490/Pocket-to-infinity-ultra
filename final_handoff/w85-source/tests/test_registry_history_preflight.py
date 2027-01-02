"""Reject impossible snapshot sets before any SQL or content hashing."""
import unittest
from unittest.mock import patch
import registry_version_audit as m
import test_registry_identity_crosswalk as fixtures
class HistoryPreflight(unittest.TestCase):
    setUp=fixtures.IdentityCrosswalk.setUp
    stage=fixtures.IdentityCrosswalk.stage
    def test_late_duplicate_and_missing_refuse_before_first_read(self):
        a=self.stage([(1,'local','a')]);b=self.stage([(1,'local','b')])
        with patch.object(m,'read_copy',wraps=m.read_copy) as read:
            for paths in ([a,b,a],[a,b,self.root/'missing']):
                with self.assertRaises(m.AuditRefusal):m.compare_history(paths)
            read.assert_not_called()
    def test_aggregate_file_cap_precedes_reads(self):
        a=self.stage([(1,'local','a')]);b=self.stage([(1,'local','a')])
        limit=a.stat().st_size+b.stat().st_size
        with patch.object(m,'MAX_HISTORY_BYTES',limit-1),patch.object(m,'read_copy',wraps=m.read_copy) as read:
            with self.assertRaises(m.AuditRefusal):m.compare_history([a,b])
            read.assert_not_called()
        with patch.object(m,'MAX_HISTORY_BYTES',limit):
            self.assertEqual(m.compare_history([a,b])['status'],'OBSERVED_BINDINGS_CONTINUOUS')
    def test_direct_same_file_refuses_before_first_read(self):
        a=self.stage([(1,'local','a')])
        with patch.object(m,'read_copy',wraps=m.read_copy) as read:
            with self.assertRaises(m.AuditRefusal):m.compare(a,a)
            read.assert_not_called()
