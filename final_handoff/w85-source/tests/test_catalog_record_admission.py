"""Total row work must not be smuggled through zero-byte categories."""
from contextlib import closing
import pathlib,sqlite3,tempfile,unittest
from unittest.mock import patch
import pocket

class RecordAdmission(unittest.TestCase):
    def fixture(self,rows,limit,valid=True):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint,blocker);")
                db.executemany("INSERT INTO records VALUES(?,?,?)",((i,"local" if valid else "",str(i) if valid else "") for i in range(rows)))
            before=p.read_bytes()
            with patch.object(pocket,"DB",p),patch.object(pocket,"CATALOG_MAX_RECORD_ROWS",limit,create=True),patch.object(pocket.core,"manifest",return_value={"tools":[],"digest":"fixture"}),patch.object(pocket.core,"node_runtime",return_value=None),patch.object(pocket,"catalog_identity_valid",wraps=pocket.catalog_identity_valid) as udf:
                result=pocket.inventory()
            self.assertEqual(p.read_bytes(),before)
            return result,udf.call_count
    def test_over_cap_refusal_precedes_identity_work(self):
        r,n=self.fixture(65,64)
        self.assertEqual((r["catalog_status"],r["total"],n),("invalid",None,0))
    def test_zero_byte_rows_refuse_before_other_checks(self):
        r,n=self.fixture(65,64,False)
        self.assertEqual((r["catalog_status"],r["total"],n),("invalid",None,0))
    def test_exact_cap_valid(self):
        r,n=self.fixture(64,64)
        self.assertEqual((r["catalog_status"],r["total"]),("ready",64))
        self.assertGreater(n,0)
