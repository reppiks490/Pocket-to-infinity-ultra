"""Explicitly supplied synthetic history; no real catalog or chronology claim."""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import registry_version_audit as audit

class HistoryAudit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def make(self,name,rows):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx,kind,name)")
            db.executemany("INSERT INTO records VALUES(?,?,?)",rows)
        return p
    def check(self,paths):
        hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        r=audit.compare_history(paths)
        self.assertEqual(hashes,[s["sha256"] for s in r["snapshots"]])
        self.assertEqual(hashes,[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])
        self.assertFalse(r["cross_snapshot_invocation_authorized"])
        self.assertFalse(r["chronology_authenticated"])
        return r
    def test_endpoint_equality_cannot_certify_continuity(self):
        a=self.make("a",[(1,"local","x"),(2,"local","always")])
        b=self.make("b",[(2,"local","always")])
        c=self.make("c",[(1,"local","x"),(2,"local","always")])
        self.assertEqual(audit.compare(a,c)["status"],"PREVIOUS_NUMERIC_BINDINGS_PRESERVED")
        r=self.check([a,b,c])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["reappeared_ids"],1)
        self.assertEqual(r["counts"]["reappeared_with_changed_identity_ids"],0)
    def test_reassignment_and_rollback_visible_despite_equal_endpoints(self):
        a=self.make("a",[(1,"local","before")])
        b=self.make("b",[(1,"local","changed")])
        c=self.make("c",[(1,"local","before")])
        r=self.check([a,b,c])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["adjacent_reassigned_ids"],1)
        self.assertEqual(r["counts"]["endpoint_restored_after_change_ids"],1)
    def test_reappeared_under_new_identity(self):
        a=self.make("a",[(1,"local","before"),(2,"local","kept")])
        b=self.make("b",[(2,"local","kept")])
        c=self.make("c",[(1,"local","new"),(2,"local","kept")])
        r=self.check([a,b,c])
        self.assertEqual(r["counts"]["reappeared_with_changed_identity_ids"],1)
        self.assertEqual(r["status"],"REVIEW")
    def test_additive_and_transaction_rollback_preserve_observed_bindings(self):
        a=self.make("a",[(1,"local","x")])
        b=self.make("b",[(1,"local","x"),(2,"local","y")])
        c=self.make("c",[(1,"local","x"),(2,"local","y")])
        with closing(sqlite3.connect(c)) as db:
            db.execute("UPDATE records SET name='not committed' WHERE idx=1")
            db.rollback()
        r=self.check([a,b,c])
        self.assertEqual(r["status"],"OBSERVED_BINDINGS_CONTINUOUS")
        self.assertEqual(r["counts"]["reappeared_ids"],0)
    def test_ambiguous_snapshot_requires_review(self):
        a=self.make("a",[(1,"local","x")])
        b=self.make("b",[(1,"local","x"),(2,"local","x")])
        c=self.make("c",[(1,"local","x"),(2,"local","y")])
        r=self.check([a,b,c])
        self.assertEqual(r["counts"]["ambiguous_snapshots"],1)
        self.assertEqual(r["status"],"REVIEW")
        self.assertNotIn('"local"',str(r))
    def test_same_physical_snapshot_refused(self):
        a=self.make("a",[(1,"local","x")])
        with self.assertRaises(audit.AuditRefusal):audit.compare_history([a,a])
    def test_late_mutation_refused(self):
        a=self.make("a",[(1,"local","x")])
        b=self.make("b",[(1,"local","x")])
        c=self.make("c",[(1,"local","x")])
        real=audit.read_copy
        def change(path,**kwargs):
            result=real(path,**kwargs)
            if path==c:
                with closing(sqlite3.connect(a)) as db,db:
                    db.execute("UPDATE records SET name='changed'")
            return result
        with patch.object(audit,"read_copy",side_effect=change):
            with self.assertRaises(audit.AuditRefusal):audit.compare_history([a,b,c])
    def test_total_record_budget(self):
        a=self.make("a",[(1,"local","x")])
        b=self.make("b",[(1,"local","x")])
        with patch.object(audit,"MAX_HISTORY_RECORDS",1,create=True):
            with self.assertRaises(audit.AuditRefusal):audit.compare_history([a,b])
    def test_history_length_budget(self):
        with self.assertRaises(audit.AuditRefusal):audit.compare_history([])
        with self.assertRaises(audit.AuditRefusal):audit.compare_history([self.root/"never-read"]*9)
