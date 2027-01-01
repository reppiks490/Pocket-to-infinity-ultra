"""Combined compatibility stops at aggregate metadata cap before later reads."""
import unittest, sqlite3
from contextlib import closing
from unittest.mock import patch
import registry_compatibility as m
import test_registry_compatibility as fixtures
class MetadataEarlyBudget(unittest.TestCase):
    setUp=fixtures.Compatibility.setUp
    make=fixtures.Compatibility.make
    def paths(self):return [self.make(str(i),[(1,"local","a")]) for i in range(3)]
    def test_reference_metadata_cap_before_next_read(self):
        rows={1:(b"a"*32,b"b"*32),2:(b"c"*32,b"d"*32)}
        with patch.object(m.route,"MAX_HISTORY_ROWS",3),patch.object(m.route,"read_reference_metadata",return_value=("OBSERVED",rows)) as read:
            with self.assertRaises(m.structure.AuditRefusal):m.compare_compatibility(self.paths())
            self.assertEqual(read.call_count,2)
    def test_route_metadata_cap_before_next_read(self):
        rows={1:(b"a"*32,)*4,2:(b"b"*32,)*4}
        with patch.object(m.route,"MAX_HISTORY_ROWS",3),patch.object(m.route,"read_route_metadata",return_value=("OBSERVED",rows)) as read:
            with self.assertRaises(m.structure.AuditRefusal):m.compare_compatibility(self.paths())
            self.assertEqual(read.call_count,2)
    def test_reference_membership_cap_before_next_read_and_exact_limit(self):
        paths=self.paths()
        with patch.object(m.route,"MAX_HISTORY_ROWS",3),patch.object(m.route,"read_reference_membership",return_value=("OBSERVED",{1,2})) as read:
            with self.assertRaises(m.structure.AuditRefusal):m.compare_compatibility(paths)
            self.assertEqual(read.call_count,2)
        # The exact-budget positive must observe a real row in each copy.
        for path in paths:
            with closing(sqlite3.connect(path)) as db,db:db.execute("INSERT INTO ref_install VALUES(1)")
        with patch.object(m.route,"MAX_HISTORY_ROWS",3),patch.object(m.route,"read_reference_membership",wraps=m.route.read_reference_membership) as read:
            r=m.compare_compatibility(paths)
            self.assertEqual(read.call_count,3)
            self.assertEqual(r["reference_membership_history"]["status"],"OBSERVED_MEMBERSHIP_UNCHANGED")
            self.assertFalse(r["execution_authorized"])
