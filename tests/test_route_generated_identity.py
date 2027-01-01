"""Only ordinary stored identity columns can certify route selection."""
import sqlite3,tempfile,pathlib,unittest,io,contextlib
from contextlib import closing
from unittest.mock import patch
import pocket,activation
class GeneratedIdentity(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def db(self,table,storage):
        p=self.root/(table+storage)
        with closing(sqlite3.connect(p)) as c,c:
            if table=='records':
                c.execute(f"CREATE TABLE records(idx,kind,raw,name GENERATED ALWAYS AS (raw) {storage})")
                c.execute("INSERT INTO records(idx,kind,raw) VALUES(1,'remote','fixture')")
                c.execute("CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker,entrypoint)")
                c.execute("INSERT INTO invoke_registry VALUES(1,'remote','fixture','invocable_now','','','{}')")
            else:
                c.execute("CREATE TABLE records(idx,kind,name)")
                c.execute("INSERT INTO records VALUES(1,'remote','fixture')")
                c.execute(f"CREATE TABLE invoke_registry(idx,raw,kind GENERATED ALWAYS AS (raw) {storage},name,invoke_status,installed_path,blocker,entrypoint)")
                c.execute("INSERT INTO invoke_registry(idx,raw,name,invoke_status,installed_path,blocker,entrypoint) VALUES(1,'remote','fixture','invocable_now','','','{}')")
        return p
    def test_generated_identity_refused_before_bridge_plan_and_execute(self):
        for table in ('records','invoke_registry'):
            for storage in ('VIRTUAL','STORED'):
                db=self.db(table,storage)
                with self.subTest(table=table,storage=storage),patch.object(pocket,'DB',db),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'}) as bridge,contextlib.redirect_stdout(io.StringIO()):
                    for run in (False,True):
                        with self.assertRaises(pocket.Refusal) as err:pocket.bound('fixture',None,run)
                        self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
                    bridge.assert_not_called()
    def test_generated_nonidentity_remains_ordinary_identity(self):
        p=self.root/'positive'
        with closing(sqlite3.connect(p)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind,name,extra GENERATED ALWAYS AS (name)); CREATE TABLE invoke_registry(idx,kind,name,invoke_status,installed_path,blocker,entrypoint); INSERT INTO records(idx,kind,name) VALUES(1,'remote','fixture'); INSERT INTO invoke_registry VALUES(1,'remote','fixture','invocable_now','','','{}');")
        with patch.object(pocket,'DB',p),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound('fixture',None,False),0)
            bridge.assert_called_once()
