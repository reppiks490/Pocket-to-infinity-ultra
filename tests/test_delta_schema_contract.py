from contextlib import closing
"""Explicit additional schema/directory closure on generated fixture only."""
import pathlib,sqlite3,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import delta_restore_fixture as r
from test_delta_restore_fixture import archive,h

class DeltaSchema(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
        p=self.root/"seed.sqlite"
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE fixture(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("INSERT INTO fixture VALUES(1,'synthetic')")
        self.files={"state/data.sqlite":p.read_bytes()}
        self.delta={"nested/note":b"note"}
        self.base=archive(self.files.items());self.patch=archive(self.delta.items())
        self.dest=self.root/"restored"
        self.contract={"table":"fixture","columns":[{"name":"id","type":"INTEGER","notnull":False,"pk":1},
                        {"name":"value","type":"TEXT","notnull":True,"pk":0}],"rows":1}
    def manifest(self,contract=True):
        m={"scope":"synthetic_fixture","base_sha256":h(self.base),"delta_sha256":h(self.patch),
           "base_files":{k:h(v) for k,v in self.files.items()},"operations":[{"op":"add","path":"nested/note"}],
           "final_files":{k:h(v) for k,v in {**self.files,**self.delta}.items()},"sqlite_paths":["state/data.sqlite"]}
        if contract:m["sqlite_contracts"]={"state/data.sqlite":[self.contract]}
        return m
    def restore(self,m):return r.restore_fixture(self.base,self.patch,m,self.dest)
    def test_optional_contract_checked(self):
        result=self.restore(self.manifest())
        self.assertEqual(result["sqlite_schema_contract_checks"],1)
        self.assertFalse(result["actual_archive_verified"])
    def test_wrong_table_columns_despite_byte_integrity_refused(self):
        # Exact valid SQLite bytes and same table name, but schema expectation differs.
        self.contract["columns"][1]["name"]="wrong_column"
        with self.assertRaises(r.RestoreRefusal):self.restore(self.manifest())
        self.assertFalse(self.dest.exists())
    def test_wrong_row_count_and_bool_refused(self):
        for count in (2,True):
            self.contract["rows"]=count
            with self.assertRaises(r.RestoreRefusal):self.restore(self.manifest())
            self.assertFalse(self.dest.exists())
    def test_legacy_integrity_only_stays_explicit(self):
        result=self.restore(self.manifest(False))
        self.assertEqual(result["sqlite_schema_contract_checks"],0)
        self.assertEqual(result["sqlite_integrity_checks"],1)
    def test_extra_empty_directory_refused(self):
        verify=r._verify_staged
        def mutate(stage,m):
            (stage/"unclaimed-empty").mkdir()
            return verify(stage,m)
        with patch.object(r,"_verify_staged",side_effect=mutate):
            with self.assertRaises(r.RestoreRefusal):self.restore(self.manifest(False))
        self.assertFalse(self.dest.exists())
    def test_schema_contract_cannot_apply_to_unchecked_path(self):
        m=self.manifest();m["sqlite_contracts"]={"nested/note":[self.contract]}
        with self.assertRaises(r.RestoreRefusal):self.restore(m)
        self.assertFalse(self.dest.exists())
