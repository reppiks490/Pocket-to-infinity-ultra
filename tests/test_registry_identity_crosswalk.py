"""Explicit identity moves remain distinct from numeric ID reassignment."""
from contextlib import closing
from pathlib import Path
import sqlite3,tempfile,unittest
import registry_version_audit as m
class IdentityCrosswalk(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name);self.n=0
    def stage(self,rows):
        self.n+=1;p=self.root/str(self.n)
        with closing(sqlite3.connect(p)) as c,c:
            c.execute("CREATE TABLE records(idx,kind,name)")
            c.executemany("INSERT INTO records VALUES(?,?,?)",rows)
        return p
    def test_adjacent_unique_identity_moves_and_returns(self):
        a=self.stage([(1,"local","a"),(2,"local","b")]);b=self.stage([(2,"local","a"),(1,"local","b")]);c=self.stage([(1,"local","a"),(2,"local","b")])
        r=m.compare_history([a,b,c]);x=r["identity_crosswalk"]
        self.assertEqual(x["adjacent_moved_unique_identities"],2)
        self.assertEqual(x["adjacent_move_observations"],4)
        self.assertEqual(x["endpoint_restored_unique_identities"],2)
        self.assertEqual(x["gap_changed_unique_identities"],0)
    def test_missing_and_ambiguous_are_observed_gaps_not_remaps(self):
        a=self.stage([(1,"local","a"),(2,"local","b")]);b=self.stage([(3,"local","b"),(4,"local","b")]);c=self.stage([(5,"local","a"),(6,"local","b")])
        r=m.compare_history([a,b,c]);x=r["identity_crosswalk"]
        self.assertEqual(x["adjacent_moved_unique_identities"],0)
        self.assertEqual(x["gap_changed_unique_identities"],2)
        self.assertEqual(x["gap_after_absence_changed_identities"],1)
        self.assertEqual(x["gap_after_ambiguity_changed_identities"],1)
        self.assertFalse(x["intervening_bindings_inferred"])
        self.assertFalse(r["cross_snapshot_invocation_authorized"])
    def test_duplicate_identity_not_certified_as_move(self):
        a=self.stage([(1,"local","a"),(2,"local","a")]);b=self.stage([(3,"local","a")])
        x=m.compare_history([a,b])["identity_crosswalk"]
        self.assertEqual(x["adjacent_moved_unique_identities"],0)
        self.assertEqual(x["gap_changed_unique_identities"],0)
        self.assertEqual(x["endpoint_restored_unique_identities"],0)
