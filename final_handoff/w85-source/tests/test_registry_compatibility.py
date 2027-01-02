"""Composite exact-snapshot structural/history evidence; synthetic only."""
from contextlib import closing
import hashlib,pathlib,sqlite3,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import registry_version_audit as history
import registry_audit as structure
import registry_compatibility as compat

class Compatibility(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
    def make(self,name,rows,*,invokes=None,legacy=False):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx,kind,name)")
            db.executemany("INSERT INTO records VALUES(?,?,?)",rows)
            if not legacy:
                db.execute("CREATE TABLE invoke_registry(idx,kind,name)")
                db.execute("CREATE TABLE ref_install(idx)")
                db.executemany("INSERT INTO invoke_registry VALUES(?,?,?)",rows if invokes is None else invokes)
        return p
    def check(self,paths):
        before=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        r=compat.compare_compatibility(paths)
        self.assertEqual(before,[x["sha256"] for x in r["stages"]])
        self.assertEqual(before,[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["chronology_authenticated"])
        return r
    def test_stable_and_structurally_consistent(self):
        a=self.make("a",[(1,"local","a")])
        b=self.make("b",[(1,"local","a"),(2,"remote","b")])
        r=self.check([a,b])
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual([s["structural_status"] for s in r["stages"]],["CONSISTENT","CONSISTENT"])
    def test_stable_records_but_invocation_identity_conflict(self):
        a=self.make("a",[(1,"local","a")])
        b=self.make("b",[(1,"local","a")],invokes=[(1,"local","different")])
        self.assertEqual(history.compare(a,b)["status"],"PREVIOUS_NUMERIC_BINDINGS_PRESERVED")
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["stages"][1]["structural_status"],"REVIEW")
    def test_legacy_pair_evidence_retained_but_structure_unverified(self):
        a=self.make("a",[(1,"local","a")],legacy=True)
        b=self.make("b",[(1,"local","a")],legacy=True)
        self.assertEqual(history.compare(a,b)["status"],"PREVIOUS_NUMERIC_BINDINGS_PRESERVED")
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual([s["structural_status"] for s in r["stages"]],["UNVERIFIED","UNVERIFIED"])
    def test_same_name_across_kinds_ambiguous_even_if_structure_consistent(self):
        rows=[(1,"local","a"),(2,"remote","a")]
        a=self.make("a",rows);b=self.make("b",rows)
        self.assertEqual(structure.audit(a)["status"],"CONSISTENT")
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertTrue(r["stages"][0]["ambiguous_name_resolution"])
    def test_numeric_addressability_not_inferred(self):
        rows=[(10**18,"local","a")]
        a=self.make("a",rows);b=self.make("b",rows)
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertTrue(r["stages"][0]["numeric_lookup_limited"])
    def test_mutation_between_history_and_structure_refused(self):
        a=self.make("a",[(1,"local","a")]);b=self.make("b",[(1,"local","a")])
        original=structure.audit
        def change(path):
            if pathlib.Path(path)==b:
                with closing(sqlite3.connect(a)) as db,db:
                    db.execute("UPDATE records SET name='changed'")
            return original(path)
        with patch.object(structure,"audit",side_effect=change):
            with self.assertRaises(structure.AuditRefusal):compat.compare_compatibility([a,b])
    def test_structural_digest_mismatch_refused(self):
        a=self.make("a",[(1,"local","a")]);b=self.make("b",[(1,"local","a")])
        original=structure.audit
        def mismatch(path):
            r=original(path)
            r["snapshot_sha256"]="0"*64
            return r
        with patch.object(structure,"audit",side_effect=mismatch):
            with self.assertRaises(structure.AuditRefusal):compat.compare_compatibility([a,b])
