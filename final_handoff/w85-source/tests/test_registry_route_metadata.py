"""Generated snapshots: stable record IDs do not imply route metadata continuity."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import registry_compatibility as c

FIELDS=("invoke_status","installed_path","entrypoint","blocker")
BASE=("synthetic_declared","fixture_alpha","fixture_entry","")

class RouteMetadataHistory(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def fixture(self,name,values=BASE,legacy=False,kind="local",present=True):
        path=self.root/(name+".sqlite")
        with closing(sqlite3.connect(path)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT)")
            db.execute("CREATE TABLE ref_install(idx INTEGER PRIMARY KEY)")
            # No affinity on optional metadata: preserve invalid typed value test.
            extra="" if legacy else ",invoke_status,installed_path,entrypoint,blocker"
            db.execute("CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT"+extra+")")
            db.execute("INSERT INTO records VALUES(1,?,?)",(kind,"fixture_name"))
            if kind!="local":db.execute("INSERT INTO ref_install VALUES(1)")
            if present:
                if legacy:db.execute("INSERT INTO invoke_registry VALUES(1,?,?)",(kind,"fixture_name"))
                else:db.execute("INSERT INTO invoke_registry VALUES(1,?,?,?,?,?,?)",(kind,"fixture_name",*values))
        return path
    def test_path_change_review_even_when_identity_and_schema_stable(self):
        p=self.fixture("a");q=self.fixture("b",("synthetic_declared","fixture_beta","fixture_entry",""))
        r=c.compare_compatibility([p,q])
        self.assertEqual(r["observed_history_status"],"OBSERVED_BINDINGS_CONTINUOUS")
        self.assertEqual(r["schema_history"]["changed_observed_transitions"],0)
        self.assertEqual(r["status"],"REVIEW")
        h=r["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["changed_distinct_ids"],1)
        self.assertEqual(h["field_changed_ids"]["installed_path"],1)
        self.assertNotIn("fixture_beta",json.dumps(r))
        self.assertFalse(r["cross_snapshot_invocation_authorized"])

    def test_reversion_and_blocker_null_empty_distinct(self):
        a=self.fixture("a");b=self.fixture("b",("synthetic_blocked","fixture_alpha","fixture_entry",None));z=self.fixture("z")
        h=c.compare_compatibility([a,b,z])["route_metadata_history"]
        self.assertEqual(h["changed_observed_transitions"],2)
        self.assertEqual(h["changed_distinct_ids"],1)
        self.assertEqual(h["endpoint_restored_after_change_ids"],1)
        self.assertEqual(h["field_changed_ids"]["invoke_status"],1)
        self.assertEqual(h["field_changed_ids"]["blocker"],1)

    def test_legacy_fields_explicitly_unverified_without_new_structural_failure(self):
        a=self.fixture("a",legacy=True);b=self.fixture("b",legacy=True)
        r=c.compare_compatibility([a,b])
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        h=r["route_metadata_history"]
        self.assertEqual(h["status"],"UNVERIFIED")
        self.assertEqual(h["unverified_stages"],2)

    def test_ordinary_unchanged_metadata_checked(self):
        a=self.fixture("a");b=self.fixture("b")
        r=c.compare_compatibility([a,b])
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(r["route_metadata_history"]["status"],"OBSERVED_METADATA_UNCHANGED")
        self.assertFalse(r["route_metadata_history"]["execution_authorized"])

    def test_invalid_metadata_type_and_budget_do_not_certify(self):
        a=self.fixture("a")
        for name,field in [("int",42),("too_long","x"*4097)]:
            b=self.fixture(name,("synthetic_declared",field,"fixture_entry",""))
            r=c.compare_compatibility([a,b])
            self.assertEqual(r["status"],"REVIEW")
            self.assertEqual(r["route_metadata_history"]["status"],"UNVERIFIED")
            self.assertEqual(r["route_metadata_history"]["unverified_stages"],1)

    def test_route_presence_change_with_stable_reference_record(self):
        a=self.fixture("a",kind="reference",present=False)
        b=self.fixture("b",kind="reference",present=True)
        r=c.compare_compatibility([a,b])
        self.assertEqual(r["observed_history_status"],"OBSERVED_BINDINGS_CONTINUOUS")
        h=r["route_metadata_history"]
        self.assertEqual(h["added_route_ids"],1)
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(r["status"],"REVIEW")
