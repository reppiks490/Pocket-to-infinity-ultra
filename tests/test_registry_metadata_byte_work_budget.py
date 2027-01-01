"""Bound cumulative hashing work, including discarded stages."""
import unittest
from unittest.mock import patch
import registry_route_metadata as m
import registry_compatibility as c
import test_registry_metadata_remaining_cap as fixtures

class ByteBudget(unittest.TestCase):
    setUp=fixtures.RemainingCap.setUp
    stage=fixtures.RemainingCap.stage
    def test_combined_budget_covers_two_stages_and_surfaces(self):
        paths=[self.stage(str(i),1) for i in range(2)]
        # Per stage route: 24 bytes; reference: 17 bytes, combined 41.
        with patch.object(m,'MAX_HISTORY_METADATA_BYTES',81,create=True):
            with self.assertRaises(m.structure.AuditRefusal):
                c.compare_compatibility(paths)
        with patch.object(m,'MAX_HISTORY_METADATA_BYTES',82,create=True):
            r=c.compare_compatibility(paths)
            self.assertFalse(r['execution_authorized'])
    def test_refusal_precedes_excess_field_digest(self):
        p=self.stage('a',1);pin=m.structure.snapshot(p)
        # first field tagged declared is 9 bytes; remaining budget is 8.
        with patch.object(m.hashlib,'sha256',side_effect=AssertionError('excess digest')) as sha:
            with self.assertRaises(m.structure.AuditRefusal):
                m.read_route_metadata(p,pin,work_budget=m.MetadataWorkBudget(8))
            sha.assert_not_called()
    def test_invalid_stage_does_not_refund_digest_work(self):
        import sqlite3
        from contextlib import closing
        p=self.stage('invalid',1)
        with closing(sqlite3.connect(p)) as db,db:
            db.execute('UPDATE invoke_registry SET installed_path=7')
        budget=m.MetadataWorkBudget(9)
        self.assertEqual(m.read_route_metadata(p,m.structure.snapshot(p),work_budget=budget),('INVALID_OR_BOUNDED_METADATA',None))
        self.assertEqual(budget.remaining,0)
        good=self.stage('good',1)
        with self.assertRaises(m.structure.AuditRefusal):
            m.read_route_metadata(good,m.structure.snapshot(good),work_budget=budget)
