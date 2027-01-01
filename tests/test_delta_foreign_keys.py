"""Intact bytes and SQLite structural integrity do not prove relational validity."""
from contextlib import closing
import hashlib,io,sqlite3,tarfile,tempfile,unittest
from pathlib import Path
import delta_restore_fixture as r

def h(data):return hashlib.sha256(data).hexdigest()
def archive(files):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode="w") as t:
        for name,data in files.items():
            i=tarfile.TarInfo(name);i.size=len(data);t.addfile(i,io.BytesIO(data))
    return out.getvalue()

class ForeignKeyRestoration(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def sqlite(self,orphan=False,declared=True):
        p=self.root/"source.sqlite"
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("CREATE TABLE parent(a,b,PRIMARY KEY(a,b))")
            db.execute("CREATE TABLE child(a,b"+(",FOREIGN KEY(a,b) REFERENCES parent(a,b)" if declared else "")+")")
            db.execute("INSERT INTO parent VALUES(1,2)")
            db.execute("INSERT INTO child VALUES(1,?)",(3 if orphan else 2,))
        with closing(sqlite3.connect(p)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchall(),[("ok",)])
            self.assertEqual(len(db.execute("PRAGMA foreign_key_check").fetchall()),int(orphan and declared))
        return p.read_bytes()
    def restore(self,data):
        a=archive({"fixture.sqlite":data}); b=archive({})
        inv={"fixture.sqlite":h(data)}
        m={"scope":"synthetic_fixture","base_sha256":h(a),"delta_sha256":h(b),
            "base_files":inv,"operations":[],"final_files":inv,"sqlite_paths":["fixture.sqlite"]}
        return r.restore_fixture(a,b,m,self.root/"restored")
    def test_orphan_with_intact_bytes_and_integrity_refused(self):
        with self.assertRaisesRegex(r.RestoreRefusal,"foreign key"):
            self.restore(self.sqlite(orphan=True))
        self.assertFalse((self.root/"restored").exists())
        self.assertFalse(list(self.root.glob(".delta-stage-*")))
    def test_composite_foreign_key_counts_one_constraint(self):
        data=self.sqlite()
        result=self.restore(data)
        self.assertEqual(result["status"],"SYNTHETIC_RESTORE_VERIFIED")
        self.assertEqual(result.get("sqlite_foreign_key_checks"),1)
        self.assertEqual(result.get("sqlite_declared_foreign_key_constraints"),1)
        self.assertEqual((self.root/"restored"/"fixture.sqlite").read_bytes(),data)
    def test_no_declarations_distinguished_from_verified_relationships(self):
        result=self.restore(self.sqlite(orphan=True,declared=False))
        self.assertEqual(result.get("sqlite_foreign_key_checks"),1)
        self.assertEqual(result.get("sqlite_declared_foreign_key_constraints"),0)
