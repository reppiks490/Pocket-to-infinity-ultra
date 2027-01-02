from contextlib import closing
"""Generated tar pairs and SQLite test data only; no actual archives."""
import hashlib,io,pathlib,sqlite3,sys,tarfile,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import delta_restore_fixture as r

def h(x):return hashlib.sha256(x).hexdigest()
def archive(items):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode="w") as t:
        for name,data in items:
            info=tarfile.TarInfo(name);info.size=len(data);t.addfile(info,io.BytesIO(data))
    return out.getvalue()

class DeltaFixture(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=pathlib.Path(tmp.name)
        with closing(sqlite3.connect(self.root/"seed.sqlite")) as db,db:
            db.execute("CREATE TABLE fixture(id INTEGER PRIMARY KEY, value TEXT)")
            db.execute("INSERT INTO fixture VALUES(1,'synthetic')")
        self.dbbytes=(self.root/"seed.sqlite").read_bytes()
        self.base={"old/readme":b"old", "old/data.sqlite":self.dbbytes,"obsolete":b"remove"}
        self.delta={"new/readme":b"new","extra":b"extra"}
        self.final={"new/readme":b"new","data.sqlite":self.dbbytes,"extra":b"extra"}
        self.ops=[{"op":"rename","path":"old/readme","to":"new/readme","old_sha256":h(b"old")},
                  {"op":"replace","path":"new/readme","old_sha256":h(b"old")},
                  {"op":"rename","path":"old/data.sqlite","to":"data.sqlite","old_sha256":h(self.dbbytes)},
                  {"op":"delete","path":"obsolete","old_sha256":h(b"remove")},
                  {"op":"add","path":"extra"}]
        self.dest=self.root/"restored"
    def manifest(self,base,delta,ops=None,final=None):
        return {"scope":"synthetic_fixture","base_sha256":h(base),"delta_sha256":h(delta),
                "base_files":{k:h(v) for k,v in self.base.items()},
                "operations":self.ops if ops is None else ops,
                "final_files":{k:h(v) for k,v in (self.final if final is None else final).items()},
                "sqlite_paths":["data.sqlite"]}
    def run_restore(self,ops=None,delta_items=None,final=None):
        a=archive(self.base.items());b=archive(self.delta.items() if delta_items is None else delta_items)
        return r.restore_fixture(a,b,self.manifest(a,b,ops,final),self.dest)
    def assert_refused(self,**kw):
        with self.assertRaises(r.RestoreRefusal):self.run_restore(**kw)
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.root.glob(".delta-stage-*")))
    def test_ordered_rename_replace_delete_add_and_sqlite(self):
        receipt=self.run_restore()
        self.assertEqual(receipt["status"],"SYNTHETIC_RESTORE_VERIFIED")
        self.assertFalse(receipt["actual_archive_verified"])
        self.assertEqual(receipt["final_files"],3)
        for name,data in self.final.items():self.assertEqual((self.dest/name).read_bytes(),data)
        self.assertFalse((self.dest/"old").exists())
        self.assertFalse((self.dest/"obsolete").exists())
        with closing(sqlite3.connect((self.dest/"data.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
            self.assertEqual(db.execute("SELECT value FROM fixture").fetchone(),("synthetic",))
    def test_wrong_operation_order_refuses(self):
        self.assert_refused(ops=[self.ops[1],self.ops[0],*self.ops[2:]])
    def test_unused_payload_and_duplicate_tar_member_refuse(self):
        self.assert_refused(delta_items=[*self.delta.items(),("unexpected",b"x")])
        self.assert_refused(delta_items=[*self.delta.items(),("extra",b"x")])
    def test_old_digest_and_prefix_collision_refuse(self):
        wrong=[dict(self.ops[0],old_sha256="0"*64),*self.ops[1:]]
        self.assert_refused(ops=wrong)
        self.assert_refused(delta_items=[*self.delta.items(),("extra/child",b"x")])
    def test_staged_mutation_is_not_published(self):
        verify=r._verify_staged
        def mutate(stage,manifest):
            (stage/"extra").write_bytes(b"mutated")
            return verify(stage,manifest)
        with patch.object(r,"_verify_staged",side_effect=mutate):self.assert_refused()
    def test_publication_failure_cleans_stage_and_existing_dest_preserved(self):
        with patch.object(r.os,"rename",side_effect=OSError("synthetic failure")):self.assert_refused()
        self.dest.mkdir();(self.dest/"original").write_bytes(b"original")
        with self.assertRaises(r.RestoreRefusal):self.run_restore()
        self.assertEqual((self.dest/"original").read_bytes(),b"original")
    def test_invalid_sqlite_even_if_final_digest_matches(self):
        self.base["old/data.sqlite"]=b"not sqlite"
        self.final["data.sqlite"]=b"not sqlite"
        self.ops[2]["old_sha256"]=h(b"not sqlite")
        self.assert_refused()
    def test_nonregular_and_traversal_members_refuse_without_writes(self):
        base=archive(self.base.items())
        for malicious in (archive([("../escape",b"x")]),):
            manifest=self.manifest(base,malicious)
            with self.assertRaises(r.RestoreRefusal):r.restore_fixture(base,malicious,manifest,self.dest)
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode="w") as tar:
            item=tarfile.TarInfo("link");item.type=tarfile.SYMTYPE;item.linkname="extra";tar.addfile(item)
        malicious=stream.getvalue()
        with self.assertRaises(r.RestoreRefusal):r.restore_fixture(base,malicious,self.manifest(base,malicious),self.dest)
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(self.root.glob(".delta-stage-*")))
    def test_source_byte_mismatch_refuses_before_stage(self):
        a=archive(self.base.items());b=archive(self.delta.items())
        manifest=self.manifest(a,b)
        with self.assertRaises(r.RestoreRefusal):r.restore_fixture(a+b"x",b,manifest,self.dest)
        self.assertFalse(self.dest.exists())
