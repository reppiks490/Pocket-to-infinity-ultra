"""Post-DB synthetic readback must keep the same bounded file contract."""
from pathlib import Path
from contextlib import closing
import sqlite3,tempfile,unittest
from unittest.mock import patch
import delta_restore_fixture as m
from test_delta_stage_recheck import tar,h
class BoundedSQLiteReadback(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        db=self.root/"sample.db"
        with closing(sqlite3.connect(db)) as c,c:c.execute("CREATE TABLE fixture(id INTEGER PRIMARY KEY)")
        self.data=db.read_bytes();self.a=tar([("data.db",self.data)]);self.b=tar([])
        self.manifest={"scope":"synthetic_fixture","base_sha256":h(self.a),"delta_sha256":h(self.b),"base_files":{"data.db":h(self.data)},"operations":[],"final_files":{"data.db":h(self.data)},"sqlite_paths":["data.db"]}
    def test_valid_sqlite_readback_does_not_use_unbounded_read_bytes(self):
        with patch.object(Path,"read_bytes",side_effect=AssertionError("unbounded read not allowed")):
            self.assertEqual(m.restore_fixture(self.a,self.b,self.manifest,self.root/"restored")["sqlite_integrity_checks"],1)
    def test_mutation_to_oversized_file_refuses_without_unbounded_read(self):
        original=m._check_schema
        def change(db,tables):
            original(db,tables)
            staged=next(self.root.glob(".delta-stage-*"))/"data.db"
            staged.write_bytes(b"x"*(m.MAX_FILE_BYTES+1))
        with patch.object(m,"_check_schema",side_effect=change),patch.object(Path,"read_bytes",side_effect=AssertionError("unbounded read not allowed")):
            with self.assertRaises(m.RestoreRefusal):m.restore_fixture(self.a,self.b,self.manifest,self.root/"restored")
        self.assertFalse((self.root/"restored").exists())
    def test_mutation_to_same_byte_symlink_refuses(self):
        original=m._check_schema
        def change(db,tables):
            original(db,tables)
            staged=next(self.root.glob(".delta-stage-*"))/"data.db";staged.unlink();staged.symlink_to(self.root/"sample.db")
        with patch.object(m,"_check_schema",side_effect=change),patch.object(Path,"read_bytes",side_effect=AssertionError("unbounded read not allowed")):
            with self.assertRaises(m.RestoreRefusal):m.restore_fixture(self.a,self.b,self.manifest,self.root/"restored")
        self.assertFalse((self.root/"restored").exists())
