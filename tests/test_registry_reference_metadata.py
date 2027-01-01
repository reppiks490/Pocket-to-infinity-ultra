"""Synthetic exact stored reference metadata continuity, not installation."""
from contextlib import closing
import hashlib,json,pathlib,sqlite3,tempfile,unittest
import registry_compatibility as compat

class ReferenceMetadata(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def fixture(self,name,values=("fixture_class","fixture_label"),legacy=False):
        p=self.root/name
        with closing(sqlite3.connect(p)) as db,db:
            db.execute("CREATE TABLE records(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT)")
            db.execute("CREATE TABLE invoke_registry(idx INTEGER PRIMARY KEY,kind TEXT,name TEXT,invoke_status,installed_path,entrypoint,blocker)")
            db.execute("INSERT INTO records VALUES(1,'reference','fixture_note')")
            db.execute("INSERT INTO invoke_registry VALUES(1,'reference','fixture_note','declared','fixture','entry',NULL)")
            db.execute("CREATE TABLE ref_install(idx INTEGER PRIMARY KEY"+("" if legacy else ",class,installed_status")+")")
            if legacy:db.execute("INSERT INTO ref_install VALUES(1)")
            else:db.execute("INSERT INTO ref_install VALUES(1,?,?)",values)
        return p
    def check(self,files):
        pins=[hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
        r=compat.compare_compatibility(files)
        self.assertEqual(pins,[s["sha256"] for s in r["stages"]])
        self.assertEqual(pins,[hashlib.sha256(p.read_bytes()).hexdigest() for p in files])
        self.assertFalse(r["execution_authorized"])
        return r
    def test_stable_membership_but_changed_class_status_requires_review(self):
        a=self.fixture("a");b=self.fixture("b",("different_class","changed_label"))
        r=self.check([a,b])
        self.assertEqual(r["reference_membership_history"]["status"],"OBSERVED_MEMBERSHIP_UNCHANGED")
        self.assertEqual(r["route_metadata_history"]["status"],"OBSERVED_METADATA_UNCHANGED")
        self.assertEqual(r["status"],"REVIEW")
        h=r["reference_metadata_history"]
        self.assertEqual(h["field_changed_ids"],{"class":1,"installed_status":1})
        self.assertFalse(h["installation_verified"])
        self.assertNotIn("changed_label",json.dumps(h))
    def test_null_empty_reversion_distinct(self):
        a=self.fixture("a",("fixture",None));b=self.fixture("b",("fixture",""));c=self.fixture("c",("fixture",None))
        r=self.check([a,b,c]);h=r["reference_metadata_history"]
        self.assertEqual(h["changed_observed_transitions"],2)
        self.assertEqual(h["endpoint_restored_after_change_ids"],1)
    def test_optional_missing_fields_distinct_from_observed_gap(self):
        a=self.fixture("a");b=self.fixture("b",legacy=True);c=self.fixture("c",("fixture_class","changed"))
        h=self.check([a,b,c])["reference_metadata_history"]
        self.assertEqual(h["unverified_stages"],1)
        self.assertEqual(h["changed_observed_transitions"],0)
        self.assertEqual(h["nonadjacent_metadata"]["changed_distinct_ids"],1)
        self.assertEqual(h["status"],"REVIEW")
    def test_legacy_unchanged_and_valid_unchanged(self):
        a=self.fixture("a",legacy=True);b=self.fixture("b",legacy=True)
        r=self.check([a,b]);self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(r["reference_metadata_history"]["status"],"UNVERIFIED")
        c=self.fixture("c");d=self.fixture("d")
        r=self.check([c,d]);self.assertEqual(r["status"],"OBSERVED_STRUCTURE_AND_HISTORY_CHECKED")
        self.assertEqual(r["reference_metadata_history"]["status"],"OBSERVED_METADATA_UNCHANGED")
    def test_invalid_optional_values_do_not_certify(self):
        a=self.fixture("a")
        for name,v in (("wrong",42),("oversized","é"*2049),("blob",b"fixture")):
            b=self.fixture(name,("fixture_class",v))
            r=self.check([a,b]);h=r["reference_metadata_history"]
            self.assertEqual(r["status"],"REVIEW")
            self.assertEqual(h["invalid_or_refused_stages"],1)
