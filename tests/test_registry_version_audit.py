"""Two synthetic snapshots only; no real catalog or activation data."""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import registry_version_audit as audit

class VersionAudit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
    def make(self,name,rows):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx,kind,name)")
            db.executemany("INSERT INTO records VALUES(?,?,?)",rows)
        return p
    def pair(self,old,new):
        a=self.make("old.db",old);b=self.make("new.db",new)
        before=[hashlib.sha256(x.read_bytes()).hexdigest() for x in (a,b)]
        r=audit.compare(a,b)
        self.assertEqual([r["before"]["sha256"],r["after"]["sha256"]],before)
        self.assertEqual([hashlib.sha256(x.read_bytes()).hexdigest() for x in (a,b)],before)
        self.assertFalse(r["cross_snapshot_invocation_authorized"])
        return r
    def test_additive_preserves_previous_numeric_bindings(self):
        r=self.pair([(1,"local","a")],[(1,"local","a"),(2,"remote","b")])
        self.assertEqual(r["status"],"PREVIOUS_NUMERIC_BINDINGS_PRESERVED")
        self.assertEqual(r["counts"]["stable_ids"],1)
        self.assertEqual(r["counts"]["added_ids"],1)
    def test_reassigned_numeric_id_is_not_compatible(self):
        r=self.pair([(512,"local","crop")],[(512,"local","reading time")])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["reassigned_ids"],1)
        self.assertEqual(r["counts"]["stable_ids"],0)
        self.assertNotIn("crop",repr(r));self.assertNotIn("reading time",repr(r))
    def test_moved_identity_detected_without_guessing_mapping(self):
        r=self.pair([(1,"local","a")],[(9,"local","a")])
        self.assertEqual(r["counts"]["moved_unique_identities"],1)
        self.assertEqual(r["counts"]["removed_ids"],1)
        self.assertEqual(r["status"],"REVIEW")
    def test_swapped_ids_count_both_reassignments_and_unique_moves(self):
        r=self.pair([(1,"local","a"),(2,"local","b")],[(1,"local","b"),(2,"local","a")])
        self.assertEqual(r["counts"]["reassigned_ids"],2)
        self.assertEqual(r["counts"]["moved_unique_identities"],2)
    def test_ambiguous_identity_does_not_invent_mapping(self):
        r=self.pair([(1,"local","a"),(2,"local","a")],[(3,"local","a")])
        self.assertEqual(r["counts"]["ambiguous_identity_groups_before"],1)
        self.assertEqual(r["counts"]["moved_unique_identities"],0)
        self.assertEqual(r["status"],"REVIEW")
    def test_identity_case_and_kind_are_exact(self):
        r=self.pair([(1,"local","A"),(2,"remote","b")],[(1,"local","a"),(2,"local","b")])
        self.assertEqual(r["counts"]["reassigned_ids"],2)
    def test_duplicate_or_malformed_record_refused(self):
        bad=self.make("bad.db",[(1,"local","a"),(1,"remote","b")])
        good=self.make("good.db",[(1,"local","a")])
        with self.assertRaises(audit.AuditRefusal):audit.compare(bad,good)
    def test_removed_id_requires_review_even_without_reassignment(self):
        r=self.pair([(1,"local","a"),(2,"local","b")],[(1,"local","a")])
        self.assertEqual(r["counts"]["removed_ids"],1)
        self.assertEqual(r["status"],"REVIEW")
    def test_snapshot_sidecar_refused(self):
        a=self.make("old.db",[(1,"local","a")]);b=self.make("new.db",[(1,"local","a")])
        a.with_name(a.name+"-wal").write_bytes(b"synthetic")
        with self.assertRaises(audit.AuditRefusal):audit.compare(a,b)
    def test_first_snapshot_changed_during_second_read_refuses(self):
        from unittest.mock import patch
        a=self.make("old.db",[(1,"local","a")]);b=self.make("new.db",[(1,"local","a")])
        real=audit.read_copy
        def changing(path,**kwargs):
            if Path(path)==b:
                with closing(sqlite3.connect(a)) as db,db:
                    db.execute("UPDATE records SET name='changed'")
            return real(path,**kwargs)
        with patch.object(audit,"read_copy",side_effect=changing):
            with self.assertRaises(audit.AuditRefusal):audit.compare(a,b)
    def test_empty_previous_snapshot_does_not_claim_meaningful_compatibility(self):
        r=self.pair([],[(1,"local","a")])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["counts"]["added_ids"],1)
