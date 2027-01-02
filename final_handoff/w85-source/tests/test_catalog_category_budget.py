"""Output taxonomy shape must be bounded before materialization."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
class CategoryBudget(unittest.TestCase):
    def run_fixture(self,kinds,count,bytes_):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);")
                db.executemany("INSERT INTO records VALUES(?,?,?)",[(i,k,str(i)) for i,k in enumerate(kinds)])
            before=p.read_bytes()
            with patch.object(pocket,"DB",p),patch.object(pocket,"CATALOG_MAX_CATEGORY_COUNT",count,create=True),patch.object(pocket,"CATALOG_MAX_CATEGORY_PAYLOAD_BYTES",bytes_,create=True),patch.object(pocket.core,"manifest",return_value={"tools":[],"digest":"fixture"}),patch.object(pocket.core,"node_runtime",return_value=None),patch.object(pocket.activation,"inspect") as inspect:
                r=pocket.inventory()
            self.assertEqual(before,p.read_bytes());inspect.assert_not_called()
            return r
    def test_distinct_category_budget(self):
        r=self.run_fixture(["a","b","c"],2,100)
        self.assertEqual((r["catalog_status"],r["total"]),("invalid",None))
    def test_payload_byte_budget_multibyte_and_aggregate(self):
        for kinds in (["é"*65],["x"*70,"y"*70]):
            with self.subTest(kinds=len(kinds)):
                r=self.run_fixture(kinds,10,128)
                self.assertEqual((r["catalog_status"],r["total"]),("invalid",None))
    def test_duplicate_rows_charge_distinct_labels_only(self):
        r=self.run_fixture(["local"]*50+["remote"]*50,2,11)
        self.assertEqual((r["catalog_status"],r["total"],r.get("local"),r.get("remote")),("ready",100,50,50))
