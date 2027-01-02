"""Do not scan replacement copies after a successful complete-set preflight."""
import unittest
from unittest.mock import patch
import registry_version_audit as m
import test_registry_identity_crosswalk as fixtures

class PreflightBinding(unittest.TestCase):
    setUp=fixtures.IdentityCrosswalk.setUp
    stage=fixtures.IdentityCrosswalk.stage
    def test_read_copy_checks_expected_before_sql(self):
        a=self.stage([(1,'local','a')])
        before=m.snapshot(a)
        replacement=self.stage([(2,'local','b')])
        replacement.replace(a)
        with patch.object(m.sqlite3,'connect',wraps=m.sqlite3.connect) as db:
            with self.assertRaises(m.AuditRefusal):
                m.read_copy(a,expected_snapshot=before)
            db.assert_not_called()

    def test_comparison_carries_preflight_into_each_read(self):
        a=self.stage([(1,'local','a')]);b=self.stage([(1,'local','a')])
        original=m.read_copy
        replacement=self.stage([(2,'local','b')])
        def change_after_first(path,**kwargs):
            result=original(path,**kwargs)
            if path==a:replacement.replace(b)
            return result
        with patch.object(m,'read_copy',side_effect=change_after_first),patch.object(m.sqlite3,'connect',wraps=m.sqlite3.connect) as db:
            with self.assertRaises(m.AuditRefusal):m.compare(a,b)
            self.assertEqual(db.call_count,1)

    def test_exact_preflight_positive(self):
        a=self.stage([(1,'local','a')]);b=self.stage([(1,'local','a')])
        self.assertEqual(m.read_copy(a,expected_snapshot=m.snapshot(a))[0]['records'],1)
        self.assertEqual(m.compare(a,b)['status'],'PREVIOUS_NUMERIC_BINDINGS_PRESERVED')
