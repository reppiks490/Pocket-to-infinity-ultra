"""Synthetic ref_install membership drift independent of route fields."""
from contextlib import closing
import hashlib,json,pathlib,sqlite3,tempfile,unittest
import registry_compatibility as compat
import registry_route_metadata as route
import registry_audit as structure

class ReferenceMembership(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def fixture(self,name,refs,legacy=False):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT)")
            db.execute("CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT,invoke_status,installed_path,entrypoint,blocker)")
            rows=[(1,"local","fixture_a"),(2,"remote","fixture_b"),(3,"reference","fixture_c")]
            db.executemany("INSERT INTO records VALUES(?,?,?)",rows)
            db.executemany("INSERT INTO invoke_registry VALUES(?,?,?,?,?,?,?)",[r+("declared","fixture","entry",None) for r in rows])
            if not legacy:
                db.execute("CREATE TABLE ref_install(idx INTEGER PRIMARY KEY)")
                db.executemany("INSERT INTO ref_install VALUES(?)",[(i,) for i in refs])
        return p
    def check(self,paths):
        pins=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
        r=compat.compare_compatibility(paths)
        self.assertEqual(pins,[x["sha256"] for x in r["stages"]])
        self.assertEqual(pins,[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths])
        self.assertFalse(r["execution_authorized"])
        return r
    def test_same_counts_swapped_reference_membership_review(self):
        a=self.fixture("a",[1,3]);b=self.fixture("b",[2,3])
        r=self.check([a,b])
        self.assertEqual(r["observed_history_status"],"OBSERVED_BINDINGS_CONTINUOUS")
        self.assertEqual(r["route_metadata_history"]["status"],"OBSERVED_METADATA_UNCHANGED")
        self.assertEqual(r["status"],"REVIEW")
        h=r["reference_membership_history"]
        self.assertEqual(h["status"],"REVIEW")
        self.assertEqual((h["added_distinct_ids"],h["removed_distinct_ids"],h["changed_adjacent_observations"]),(1,1,1))
        self.assertNotIn("fixture_a",json.dumps(h))
    def test_ref_membership_restored_across_observed_transition(self):
        a=self.fixture("a",[1,3]);b=self.fixture("b",[2,3]);c=self.fixture("c",[1,3])
        r=self.check([a,b,c]);h=r["reference_membership_history"]
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual((h["changed_adjacent_observations"],h["endpoint_restored_membership_ids"]),(2,2))
    def test_gap_is_not_an_adjacent_change(self):
        a=self.fixture("a",[1,3]);b=self.fixture("b",[],legacy=True);c=self.fixture("c",[2,3]);d=self.fixture("d",[1,3])
        r=self.check([a,b,c,d]);h=r["reference_membership_history"]
        self.assertEqual(h["unverified_stages"],1)
        self.assertEqual((h["changed_adjacent_observations"],h["changed_nonadjacent_observations"]),(1,1))
        self.assertEqual((h["nonadjacent_added_distinct_ids"],h["nonadjacent_removed_distinct_ids"]),(1,1))
        self.assertEqual(h["endpoint_restored_membership_ids"],2)
        self.assertFalse(h["intervening_membership_inferred"])
    def test_unchanged_membership(self):
        a=self.fixture("a",[3]);b=self.fixture("b",[3])
        r=self.check([a,b]);h=r["reference_membership_history"]
        self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(h["status"],"OBSERVED_MEMBERSHIP_UNCHANGED")
        self.assertEqual(h["changed_adjacent_observations"],0)
    def test_known_empty_not_unverified_and_invalid_membership_refused(self):
        from unittest.mock import patch
        a=self.fixture("empty",[]);b=self.fixture("nonempty",[1,3])
        left=route.read_reference_membership(a,structure.snapshot(a))
        self.assertEqual(left,("OBSERVED",set()))
        right=route.read_reference_membership(b,structure.snapshot(b))
        self.assertEqual(route.compare_reference_membership([left,right])["added_distinct_ids"],2)
        with patch.object(route,"MAX_ROWS",1):
            self.assertEqual(route.read_reference_membership(b,structure.snapshot(b)),("INVALID_OR_BOUNDED_MEMBERSHIP",None))
        path=self.root/"invalid"
        with closing(sqlite3.connect(path)) as db,db:
            db.execute("CREATE TABLE ref_install(idx)")
            db.executemany("INSERT INTO ref_install VALUES(?)",[(1,),(1,)])
        self.assertEqual(route.read_reference_membership(path,structure.snapshot(path)),("INVALID_OR_BOUNDED_MEMBERSHIP",None))
