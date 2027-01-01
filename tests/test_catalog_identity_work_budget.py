"""Record and invocation identity payloads bound before Python callbacks."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
class IdentityWorkBudget(unittest.TestCase):
    def fixture(self,records,invocations,budget):
        with tempfile.TemporaryDirectory() as tmp:
            dbpath=pathlib.Path(tmp)/'catalog.sqlite'
            with closing(sqlite3.connect(dbpath)) as db,db:
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);')
                db.executemany('INSERT INTO records VALUES(?,?,?)',records)
                db.executemany("INSERT INTO invoke_registry VALUES(?,?,?,'','invocable_now','[]')",invocations)
            before=dbpath.read_bytes()
            with patch.object(pocket,'DB',dbpath),patch.object(pocket,'CATALOG_MAX_IDENTITY_WORK_BYTES',budget,create=True),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(pocket.core,'node_runtime',return_value=None),patch.object(pocket,'catalog_identity_valid',wraps=pocket.catalog_identity_valid) as validate,patch.object(pocket.activation,'inspect',return_value={'dir':'fixture'}) as inspect:
                result=pocket.inventory()
            self.assertEqual(dbpath.read_bytes(),before)
            return result,validate.call_count,inspect.call_count
    def test_oversized_record_identity_refuses_before_callbacks(self):
        r,v,i=self.fixture([(1,'local','é'*100)],[],128)
        self.assertEqual((r['catalog_status'],r['total'],v,i),('invalid',None,0,0))
    def test_repeated_rows_charge_aggregate_identity_work(self):
        r,v,i=self.fixture([(j,'local','x'*35) for j in range(4)],[],128)
        self.assertEqual((r['catalog_status'],v,i),('invalid',0,0))
    def test_invocation_kind_is_part_of_work(self):
        row=(1,'local','a');r,v,i=self.fixture([row],[(1,'x'*140,'a')],128)
        self.assertEqual((r['catalog_status'],v,i),('invalid',0,0))
    def test_exact_budget_accepts_and_preserves_match(self):
        row=(1,'local','é');r,v,i=self.fixture([row],[row],14)
        self.assertEqual((r['catalog_status'],r['registry']['identity_matched_rows'],i),('ready',1,1));self.assertGreater(v,0)
