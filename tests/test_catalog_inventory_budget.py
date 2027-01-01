"""Bound materialized invocation metadata before Python inspection."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket

class InventoryBudget(unittest.TestCase):
    def fixture(self,values,budget,rows):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint,blocker);")
                for i,v in enumerate(values,1):
                    db.execute("INSERT INTO records VALUES(?,'local',?)",(i,str(i)))
                    db.execute("INSERT INTO invoke_registry VALUES(?,'local',?,'','invocable_now','[]',?)",(i,str(i),v))
            before=p.read_bytes()
            with patch.object(pocket,"DB",p),patch.object(pocket,"CATALOG_MAX_INVOCATION_PAYLOAD_BYTES",budget,create=True),patch.object(pocket,"CATALOG_MAX_INVOCATION_ROWS",rows,create=True),patch.object(pocket.core,"manifest",return_value={"tools":[],"digest":"fixture"}),patch.object(pocket.core,"node_runtime",return_value=None),patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                r=pocket.inventory()
            self.assertEqual(p.read_bytes(),before)
            return r,inspect.call_count
    def test_utf8_payload_budget_refuses_before_inspection(self):
        r,n=self.fixture(["é"*100],128,10)
        self.assertEqual((r["catalog_status"],r["total"],n),("invalid",None,0))
    def test_aggregate_payload_budget_not_per_row(self):
        r,n=self.fixture(["x"*70,"x"*70],128,10)
        self.assertEqual((r["catalog_status"],r["total"],n),("invalid",None,0))
    def test_row_count_budget_refuses_even_empty_optional_text(self):
        r,n=self.fixture(["","",""],1000,2)
        self.assertEqual((r["catalog_status"],r["total"],n),("invalid",None,0))
    def test_small_fixture_passes(self):
        r,n=self.fixture(["a","b"],128,2)
        self.assertEqual((r["catalog_status"],r["total"],n),("ready",2,2))
