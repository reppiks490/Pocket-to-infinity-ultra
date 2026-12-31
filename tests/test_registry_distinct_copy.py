"""Two-copy API cannot claim compatibility from the same physical file."""
from contextlib import closing
from pathlib import Path
import hashlib
import os
import shutil
import sqlite3
import tempfile
import unittest
import registry_version_audit as audit

class DistinctCopies(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory();self.addCleanup(root.cleanup);self.root=Path(root.name)
        self.a=self.root/"a.sqlite"
        with closing(sqlite3.connect(self.a)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT)")
            db.execute("INSERT INTO records VALUES(1,'reference','fixture')")
    def test_same_path_refused(self):
        with self.assertRaisesRegex(audit.AuditRefusal,"distinct physical copies"):
            audit.compare(self.a,self.a)
    def test_hardlink_refused(self):
        b=self.root/"alias.sqlite";os.link(self.a,b)
        with self.assertRaisesRegex(audit.AuditRefusal,"distinct physical copies"):
            audit.compare(self.a,b)
    def test_distinct_physical_copies_can_have_equal_bytes(self):
        b=self.root/"b.sqlite";shutil.copyfile(self.a,b)
        self.assertNotEqual(self.a.stat().st_ino,b.stat().st_ino)
        self.assertEqual(hashlib.sha256(self.a.read_bytes()).digest(),hashlib.sha256(b.read_bytes()).digest())
        result=audit.compare(self.a,b)
        self.assertEqual(result["status"],"PREVIOUS_NUMERIC_BINDINGS_PRESERVED")
        self.assertEqual(result["counts"]["stable_ids"],1)
        self.assertFalse(result["cross_snapshot_invocation_authorized"])
