"""Aggregate remaining metadata caps apply before digest/materialization."""
import sqlite3,tempfile,unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import registry_route_metadata as m
import registry_compatibility as c
import test_registry_compatibility as f
class RemainingCap(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def stage(self,name,rows):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx,kind,name)")
            db.execute("CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,entrypoint,blocker)")
            db.execute("CREATE TABLE ref_install(idx,class,installed_status)")
            for i in range(rows):
                db.execute("INSERT INTO records VALUES(?, 'reference',?)",(i,'n'+str(i)))
                db.execute("INSERT INTO invoke_registry VALUES(?, 'reference',?, 'declared','fixture','entry','')",(i,'n'+str(i)))
                db.execute("INSERT INTO ref_install VALUES(?,'fixture','declared')",(i,))
        return p
    def test_each_metadata_reader_refuses_before_digest_at_zero_remaining(self):
        p=self.stage('a',10);pin=m.structure.snapshot(p)
        for method in (m.read_route_metadata,m.read_reference_metadata):
            with self.subTest(method=method.__name__),patch.object(m.hashlib,'sha256',side_effect=AssertionError('must not digest')) as sha:
                with self.assertRaises(m.structure.AuditRefusal):method(p,pin,row_limit=0)
                sha.assert_not_called()
    def test_membership_and_empty_exact_limit(self):
        p=self.stage('a',2);pin=m.structure.snapshot(p)
        self.assertEqual(m.read_reference_membership(p,pin,row_limit=2),('OBSERVED',{0,1}))
        with self.assertRaises(m.structure.AuditRefusal):m.read_reference_membership(p,pin,row_limit=1)
        empty=self.stage('b',0);expected=m.structure.snapshot(empty)
        self.assertEqual(m.read_reference_membership(empty,expected,row_limit=0),('OBSERVED',set()))
        self.assertEqual(m.read_route_metadata(empty,expected,row_limit=0),('OBSERVED',{}))
    def test_combined_remaining_budget_passed_to_each_reader(self):
        paths=[self.stage(str(i),1) for i in range(2)]
        with patch.object(m,'MAX_HISTORY_ROWS',2),patch.object(m,'read_route_metadata',wraps=m.read_route_metadata) as route,patch.object(m,'read_reference_metadata',wraps=m.read_reference_metadata) as meta,patch.object(m,'read_reference_membership',wraps=m.read_reference_membership) as member:
            c.compare_compatibility(paths)
            for spy in (route,meta,member):
                self.assertEqual([call.kwargs['row_limit'] for call in spy.call_args_list],[2,1])
