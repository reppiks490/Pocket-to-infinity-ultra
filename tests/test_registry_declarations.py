"""No real registry: exact stored declaration drift on independent synthetic DBs."""
from contextlib import closing
import hashlib,pathlib,sqlite3,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import registry_compatibility as compat
import registry_declarations as decl
import registry_audit as audit

class DeclarationHistory(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def make(self,name,status="declared",entry="fixture:one",legacy=False):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx,kind,name)")
            db.execute("INSERT INTO records VALUES(1,'local','fixture')")
            db.execute("CREATE TABLE ref_install(idx)")
            if legacy:
                db.execute("CREATE TABLE invoke_registry(idx,kind,name)")
                db.execute("INSERT INTO invoke_registry VALUES(1,'local','fixture')")
            else:
                db.execute("CREATE TABLE invoke_registry(idx,kind,name,invoke_status,entrypoint)")
                db.execute("INSERT INTO invoke_registry VALUES(1,'local','fixture',?,?)",(status,entry))
        return p
    def check(self,paths):
        hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        r=decl.compare_declarations(paths)
        self.assertEqual([s["sha256"] for s in r["stages"]],hashes)
        self.assertEqual([hashlib.sha256(p.read_bytes()).hexdigest() for p in paths],hashes)
        self.assertFalse(r["invocation_authorized"])
        self.assertFalse(r["chronology_authenticated"])
        return r
    def test_status_change_hidden_by_structural_identity(self):
        a=self.make("a");b=self.make("b",status="quarantined")
        self.assertEqual(compat.compare_compatibility([a,b])["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        r=self.check([a,b]);self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["status_changed_ids"],1)
        self.assertNotIn("quarantined",repr(r))
    def test_entrypoint_change_and_endpoint_restore(self):
        a=self.make("a");b=self.make("b",entry="fixture:two");c=self.make("c")
        r=self.check([a,b,c]);self.assertEqual(r["counts"]["entrypoint_changed_ids"],1)
        self.assertEqual(r["counts"]["endpoint_restored_after_change_ids"],1)
        self.assertEqual(r["status"],"REVIEW")
    def test_legacy_metadata_unknown_no_gap_inference(self):
        a=self.make("a");b=self.make("b",legacy=True);c=self.make("c")
        r=self.check([a,b,c]);self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["unverified_stages"],1)
        self.assertEqual(r["counts"]["status_changed_ids"],0)
    def test_unchanged_declared_does_not_authorize(self):
        a=self.make("a");b=self.make("b")
        r=self.check([a,b]);self.assertEqual(r["status"],"OBSERVED_DECLARATIONS_CHECKED")
    def test_null_metadata_not_clean_and_nontext_refused(self):
        a=self.make("a");b=self.make("b",entry=None)
        self.assertEqual(self.check([a,b])["status"],"REVIEW")
        c=self.make("c",status=b"malformed")
        with self.assertRaises(audit.AuditRefusal):decl.compare_declarations([a,c])
    def test_mutation_between_component_reads_refused(self):
        a=self.make("a");b=self.make("b")
        original=decl._read_declarations
        def mutate(path):
            if pathlib.Path(path)==b:
                with closing(sqlite3.connect(a)) as db,db:db.execute("UPDATE invoke_registry SET invoke_status='changed'")
            return original(path)
        with patch.object(decl,"_read_declarations",side_effect=mutate):
            with self.assertRaises(audit.AuditRefusal):decl.compare_declarations([a,b])
