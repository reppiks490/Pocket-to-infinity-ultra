"""Exact scoped schema drift, with a separately evaluated SQL lookup oracle."""
from contextlib import closing
import hashlib
import pathlib
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import registry_audit as audit
import registry_compatibility as compat

class SchemaHistory(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)

    def make(self,name,collation="BINARY",unique=False,trigger=None,extra=False,add=False,legacy=False):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute(f"CREATE TABLE records(idx,kind,name TEXT COLLATE {collation})")
            db.execute("INSERT INTO records VALUES(1,'local','CaseName')")
            if not legacy:
                db.execute(f"CREATE TABLE invoke_registry(idx,kind,name TEXT COLLATE {collation})")
                db.execute("INSERT INTO invoke_registry VALUES(1,'local','CaseName')")
                db.execute("CREATE TABLE ref_install(idx)")
            if add:
                db.execute("INSERT INTO records VALUES(2,'local','Second')")
                db.execute("INSERT INTO invoke_registry VALUES(2,'local','Second')")
            if unique:
                db.execute("CREATE UNIQUE INDEX fixture_constraint ON records(idx)")
            if trigger is not None:
                db.execute(f"CREATE TRIGGER fixture_trigger AFTER INSERT ON records BEGIN SELECT '{trigger}'; END")
            if extra:
                db.execute("CREATE TABLE unrelated_table(value)")
        return p

    def check(self,paths):
        expected=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        result=compat.compare_compatibility(paths)
        self.assertEqual(expected,[x["sha256"] for x in result["stages"]])
        self.assertEqual(expected,[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])
        self.assertFalse(result["execution_authorized"])
        return result

    def test_collation_change_is_detected_with_distinct_lookup_oracle(self):
        a,b=self.make("a"),self.make("b",collation="NOCASE")
        # Exact native-main query, confined to generated rows. Same stored keys.
        def lookup(p):
            with closing(sqlite3.connect(p)) as db:
                return db.execute("SELECT idx FROM invoke_registry WHERE name=? ORDER BY idx",("casename",)).fetchall()
        self.assertEqual((lookup(a),lookup(b)),([] ,[(1,)]))
        self.assertEqual([audit.audit(p)["status"] for p in (a,b)],["CONSISTENT"]*2)
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],1)

    def test_unique_constraint_removal_detected_with_same_rows(self):
        a,b=self.make("a",unique=True),self.make("b")
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],1)

    def test_trigger_change_report_is_redacted(self):
        a,b=self.make("a",trigger="fixture_private_marker_A"),self.make("b",trigger="fixture_private_marker_B")
        r=self.check([a,b])
        self.assertEqual(r["status"],"REVIEW")
        self.assertNotIn("fixture_private_marker",repr(r))
        self.assertNotIn("fixture_trigger",repr(r))

    def test_same_schema_with_added_rows_stays_clean(self):
        r=self.check([self.make("a"),self.make("b",add=True)])
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],0)

    def test_unrelated_schema_change_outside_scope(self):
        r=self.check([self.make("a"),self.make("b",extra=True)])
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],0)

    def test_restored_schema_does_not_hide_intermediate_change(self):
        r=self.check([self.make("a"),self.make("b",unique=True),self.make("c")])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],2)
        self.assertTrue(r["schema_history"]["endpoint_restored_after_observed_change"])

    def test_legacy_stage_does_not_invent_transition(self):
        r=self.check([self.make("a"),self.make("b",legacy=True),self.make("c",unique=True)])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["schema_history"]["unverified_stages"],1)
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],0)
        self.assertIsNone(r["stages"][1]["schema_sha256"])

    def test_budget_fail_closed(self):
        p=self.make("a",unique=True)
        with patch.object(audit,"MAX_SCHEMA_OBJECTS",2,create=True):
            with self.assertRaises(audit.AuditRefusal):
                audit.audit(p)

    def test_changed_known_ddl_across_unverified_stage(self):
        r=self.check([self.make("a"),self.make("b",legacy=True),
                      self.make("c",collation="NOCASE")])
        s=r["schema_history"]
        self.assertEqual(s.get("changed_nonadjacent_observations"),1)
        self.assertEqual(s["changed_observed_transitions"],0)
        self.assertFalse(s["endpoint_restored_after_observed_change"])
        self.assertEqual(r["status"],"REVIEW")

    def test_equal_known_ddl_across_gap_remains_unverified(self):
        r=self.check([self.make("a"),self.make("b",legacy=True),self.make("c")])
        s=r["schema_history"]
        self.assertEqual(s.get("changed_nonadjacent_observations"),0)
        self.assertEqual(s["unverified_stages"],1)
        self.assertFalse(s["endpoint_restored_after_observed_change"])
        self.assertEqual(r["status"],"REVIEW")

    def test_restore_observed_across_two_gaps(self):
        r=self.check([self.make("a"),self.make("b",legacy=True),
                      self.make("c",unique=True),self.make("d",legacy=True),
                      self.make("e")])
        s=r["schema_history"]
        self.assertEqual(s.get("changed_nonadjacent_observations"),2)
        self.assertEqual(s["changed_observed_transitions"],0)
        self.assertTrue(s["endpoint_restored_after_observed_change"])

    def test_adjacent_and_nonadjacent_counts_disjoint(self):
        r=self.check([self.make("a"),self.make("b",unique=True),
                      self.make("c",legacy=True),self.make("d")])
        s=r["schema_history"]
        self.assertEqual(s["changed_observed_transitions"],1)
        self.assertEqual(s.get("changed_nonadjacent_observations"),1)
        self.assertTrue(s["endpoint_restored_after_observed_change"])
