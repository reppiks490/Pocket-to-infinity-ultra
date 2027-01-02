"""Fixed synthetic retrieval oracle; never infer invocation permissions."""
from contextlib import closing
import pathlib,sqlite3,sys,tempfile,types,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket
import intent_retrieval as intent

ROWS=[
    {"id":1,"name":"invoice.due_date","aliases":["payment deadline"],"description":"invoice due date","state":"unverified"},
    {"id":2,"name":"invoice.summary","aliases":[],"description":"invoice totals and counts","state":"declared"},
    {"id":3,"name":"group.by","aliases":["grouping"],"description":"aggregate transactions by region","state":"declared"},
    {"id":4,"name":"café","aliases":[],"description":"drink notes","state":"blocked"},
    {"id":5,"name":"length.convert","aliases":["convert units"],"description":"length units","state":"declared"},
    {"id":6,"name":"mass.convert","aliases":["convert units"],"description":"mass units","state":"unverified"},
]
ORACLE=[
    ("invoice.due_date",{1}),("date invoice due",{1}),("payment deadline",{1}),
    ("aggregate region",{3}),("CAFÉ",{4}),("convert units",{5,6}),
    ("never present",set())
]
class IntentRetrieval(unittest.TestCase):
    def test_literal_order_unicode_and_alias_gain_against_native_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"synthetic.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("""CREATE TABLE records(idx,kind,name,description,origin,url,status);
                CREATE TABLE ref_install(idx,class,installed_status);
                CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker);""")
                db.executemany("INSERT INTO records VALUES(?,'local',?,?, 'fixture','','declared')",
                               [(x["id"],x["name"],x["description"]) for x in ROWS])
            base_hits=advanced_hits=0
            total=sum(len(targets) for _,targets in ORACLE)
            for query,targets in ORACLE:
                with patch.object(pocket,"DB",p):
                    base={r["idx"] for r in pocket.registry_search(types.SimpleNamespace(query=query,kind=None,limit=3))}
                r=intent.rank(query,ROWS,k=3)
                advanced={x["id"] for x in r["candidates"]}
                base_hits+=len(targets&base)
                advanced_hits+=len(targets&advanced)
                self.assertEqual(advanced,targets,query)
                self.assertFalse(r["invocation_authorized"])
            self.assertEqual(total,7)
            self.assertEqual(base_hits,1)
            self.assertEqual(advanced_hits,7)
    def test_ties_abstain_despite_permission_labels(self):
        r=intent.rank("convert units",ROWS,k=1)
        self.assertEqual(r["status"],"AMBIGUOUS")
        self.assertIsNone(r["suggested_id"])
        self.assertEqual(r["best_ties"],2)
    def test_blocked_discovery_never_grants_authority(self):
        r=intent.rank("café",ROWS)
        self.assertIsNone(r["suggested_id"])
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertEqual(r["candidates"][0]["id"],4)
        self.assertFalse(r["invocation_authorized"])
        self.assertEqual(r["candidates"][0]["declared_state"],"blocked")
    def test_unverified_top_hit_requires_review_not_lower_rank_fallback(self):
        r=intent.rank("invoice.due_date",ROWS)
        self.assertEqual(r["status"],"REVIEW_REQUIRED")
        self.assertIsNone(r["suggested_id"])
        self.assertEqual(r["candidates"][0]["id"],1)
    def test_bad_queries_rejected(self):
        for query in ("","   ","x"*4097,chr(0xd800),"a\x00b",123):
            with self.subTest(query=repr(query)[:50]):
                with self.assertRaises(ValueError):intent.rank(query,ROWS)
    def test_duplicate_identity_refused(self):
        with self.assertRaises(ValueError):intent.rank("café",ROWS+[ROWS[0]])
    def test_order_invariance(self):
        self.assertEqual(intent.rank("convert units",ROWS),intent.rank("convert units",ROWS[::-1]))
    def test_no_candidate_is_not_a_fallback_route(self):
        r=intent.rank("missing words",ROWS)
        self.assertEqual(r["status"],"NO_MATCH")
        self.assertIsNone(r["suggested_id"])
if __name__=="__main__":unittest.main()
