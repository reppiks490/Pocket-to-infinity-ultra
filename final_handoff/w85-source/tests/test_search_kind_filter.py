"""Explicit kind filters are bounded text and never affinity-coerced."""
from contextlib import closing
import pathlib,sqlite3,tempfile,types,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class KindFilter(unittest.TestCase):
    def test_invalid_explicit_filter_refuses_before_registry(self):
        for kind in ("",False,True,0,123,[],b"local","x\x00","\n","a"*4097,"é"*2049):
            with self.subTest(type=type(kind).__name__),patch.object(pocket,"rows",return_value=[]) as read:
                with self.assertRaises(pocket.Refusal) as err:pocket.registry_search(types.SimpleNamespace(query="needle",kind=kind,limit=10))
                self.assertEqual(err.exception.code,"INPUT_INVALID");read.assert_not_called()
    def test_affinity_numeric_kind_does_not_supply_text_filter_hit(self):
        with tempfile.TemporaryDirectory() as t:
            db=pathlib.Path(t)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as c,c:
                c.executescript("CREATE TABLE records(idx,kind INTEGER,name,description,origin,url,status); CREATE TABLE ref_install(idx,class,installed_status); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker); INSERT INTO records VALUES(1,123,'needle','other','fixture','','ready'),(2,'local','needle','other','fixture','','ready');")
            with patch.object(pocket,"DB",db):
                def query(kind):return pocket.registry_search(types.SimpleNamespace(query="needle",kind=kind,limit=10))
                self.assertEqual(query("123"),[])
                self.assertEqual([x["idx"] for x in query("local")],[2])
                self.assertEqual({x["idx"] for x in query(None)},{1,2})
    def test_text_numeric_kind_preserved_when_actually_text(self):
        with tempfile.TemporaryDirectory() as t:
            db=pathlib.Path(t)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as c,c:
                c.executescript("CREATE TABLE records(idx,kind,name,description,origin,url,status); CREATE TABLE ref_install(idx,class,installed_status); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker); INSERT INTO records VALUES(1,123,'needle','other','fixture','','ready'),(2,'123','needle','other','fixture','','ready');")
            with patch.object(pocket,"DB",db):
                ans=pocket.registry_search(types.SimpleNamespace(query="needle",kind="123",limit=10))
                self.assertEqual([x["idx"] for x in ans],[2])
if __name__=="__main__":unittest.main()
