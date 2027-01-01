"""Search result limits must bound bytes as well as count."""
from contextlib import closing
import pathlib,sqlite3,tempfile,types,unittest
from unittest.mock import patch
import pocket
class SearchResources(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=pathlib.Path(t.name)/"catalog.sqlite"
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind,name,description,origin,url,status); CREATE TABLE ref_install(idx,class,installed_status); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker);")
            c.executemany("INSERT INTO records VALUES(?,?,?,?,?,?,?)",[(i,"local",f"needle{i}","é"*120,"fixture","","ready") for i in range(1,5)])
    def search(self,limit=4):
        with patch.object(pocket,"DB",self.db):
            return pocket.registry_search(types.SimpleNamespace(query="needle",kind=None,limit=limit))
    def test_total_candidate_bytes_bounded_without_partial_results(self):
        with patch.object(pocket,"SEARCH_RESULT_BYTES",700,create=True):
            self.assertEqual([r["idx"] for r in self.search(1)],[1])
            with self.assertRaises(pocket.Refusal) as err:self.search()
            self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
    def test_vm_step_budget_refuses_before_return(self):
        with patch.object(pocket,"SEARCH_VM_CALLBACKS",0,create=True),patch.object(pocket,"SEARCH_VM_INTERVAL",1,create=True):
            with self.assertRaises(pocket.Refusal) as err:self.search()
            self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
    def test_default_limits_keep_exact_result_order(self):
        self.assertEqual([r["idx"] for r in self.search()],[1,2,3,4])
