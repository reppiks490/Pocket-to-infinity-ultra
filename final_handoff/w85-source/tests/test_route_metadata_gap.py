"""Preserve observable metadata evidence across absent and unverified stages."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
import registry_compatibility as compatibility

class RouteMetadataGap(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name)
    def fixture(self,name,path_value="fixture_alpha",legacy=False,present=True):
        p=self.root/(name+".sqlite")
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT)")
            db.execute("CREATE TABLE ref_install(idx INTEGER PRIMARY KEY)")
            db.execute("CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT"+
                       ("" if legacy else ",invoke_status,installed_path,entrypoint,blocker")+")")
            db.execute("INSERT INTO records VALUES(1,'reference','fixture_name')")
            db.execute("INSERT INTO ref_install VALUES(1)")
            if present:
                if legacy: db.execute("INSERT INTO invoke_registry VALUES(1,'reference','fixture_name')")
                else: db.execute("INSERT INTO invoke_registry VALUES(1,'reference','fixture_name','synthetic_declared',?,'fixture_entry','')",(path_value,))
        return p
    def test_known_endpoints_differ_across_unverified_stage(self):
        a,b,c=self.fixture("a"),self.fixture("b",legacy=True),self.fixture("c","fixture_beta")
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["changed_observed_transitions"],0)
        self.assertEqual(h["unverified_stages"],1)
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],1)
        self.assertEqual(h["nonadjacent_metadata"]["field_changed_ids"]["installed_path"],1)
    def test_reappeared_route_changes_metadata(self):
        a,b,c=self.fixture("a"),self.fixture("b",present=False),self.fixture("c","fixture_beta")
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],1)
        self.assertEqual(h["nonadjacent_metadata"]["after_verified_absence_changed_ids"],1)
        self.assertEqual(h["nonadjacent_metadata"]["field_changed_ids"]["installed_path"],1)
    def test_same_endpoints_across_unknown_do_not_assert_continuity(self):
        a,b,c=self.fixture("a"),self.fixture("b",legacy=True),self.fixture("c")
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"UNVERIFIED")
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],0)
        self.assertFalse(h["chronology_authenticated"])
    def test_adjacent_change_not_double_counted_as_gap(self):
        a,b=self.fixture("a"),self.fixture("b","fixture_beta")
        h=compatibility.compare_compatibility([a,b])["route_metadata_history"]
        self.assertEqual(h["changed_distinct_ids"],1)
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],0)
    def test_gap_change_restored_at_final_endpoint(self):
        a,b,c,d=self.fixture("a"),self.fixture("b",present=False),self.fixture("c","fixture_beta"),self.fixture("d")
        h=compatibility.compare_compatibility([a,b,c,d])["route_metadata_history"]
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],1)
        self.assertEqual(h["nonadjacent_metadata"]["endpoint_restored_after_change_ids"],1)
        self.assertEqual(h["changed_observed_transitions"],3)

    def test_known_route_removal_across_unknown_metadata_stage(self):
        a,b,c=self.fixture("a"),self.fixture("b",legacy=True),self.fixture("c",present=False)
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["removed_route_ids"],0)
        self.assertEqual(h["nonadjacent_route_membership"]["removed_route_ids"],1)
        self.assertEqual(h["nonadjacent_route_membership"]["added_route_ids"],0)

    def test_known_route_addition_across_unknown_metadata_stage(self):
        a,b,c=self.fixture("a",present=False),self.fixture("b",legacy=True),self.fixture("c")
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["added_route_ids"],0)
        self.assertEqual(h["nonadjacent_route_membership"]["added_route_ids"],1)
        self.assertEqual(h["nonadjacent_route_membership"]["removed_route_ids"],0)

    def test_membership_restored_across_gap_without_metadata_change(self):
        a,b,c,d,e=self.fixture("a"),self.fixture("b",legacy=True),self.fixture("c",present=False),self.fixture("d",legacy=True),self.fixture("e")
        h=compatibility.compare_compatibility([a,b,c,d,e])["route_metadata_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual(h["changed_observed_transitions"],0)
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],0)
        m=h["nonadjacent_route_membership"]
        self.assertEqual(m["added_route_ids"],1)
        self.assertEqual(m["removed_route_ids"],1)
        self.assertEqual(m["changed_observations"],2)
        self.assertEqual(m["endpoint_restored_membership_ids"],1)
        self.assertFalse(m["intervening_membership_inferred"])

    def test_known_equal_membership_across_gap_not_continuity(self):
        a,b,c=self.fixture("a",present=False),self.fixture("b",legacy=True),self.fixture("c",present=False)
        h=compatibility.compare_compatibility([a,b,c])["route_metadata_history"]
        self.assertEqual(h["status"],"UNVERIFIED")
        self.assertEqual(h["nonadjacent_route_membership"]["changed_observations"],0)
        self.assertEqual(h["nonadjacent_route_membership"]["endpoint_restored_membership_ids"],0)
