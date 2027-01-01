"""Generated metadata must not supply route admission state."""
import sqlite3,tempfile,pathlib,unittest,io,contextlib
from contextlib import closing
from unittest.mock import patch
import pocket
class GeneratedMetadata(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name)
    def db(self,field):
        p=self.root/field;fields=['idx','kind','name','invoke_status','installed_path','blocker','entrypoint']
        values=[1,'remote','fixture','invocable_now','','','{}']
        decl=[f'{f} GENERATED ALWAYS AS (raw)' if f==field else f for f in fields]
        cols=[('raw' if f==field else f) for f in fields]
        if field!='ordinary':decl.append('raw')
        with closing(sqlite3.connect(p)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind,name); INSERT INTO records VALUES(1,'remote','fixture');")
            c.execute('CREATE TABLE invoke_registry('+','.join(decl)+')')
            c.execute('INSERT INTO invoke_registry('+','.join(cols)+') VALUES(?,?,?,?,?,?,?)',values)
        return p
    def test_generated_admission_metadata_refused(self):
        for name in ('invoke_status','installed_path','blocker','entrypoint'):
            p=self.db(name)
            with self.subTest(field=name),patch.object(pocket,'DB',p),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'}) as bridge,contextlib.redirect_stdout(io.StringIO()):
                for mode in (False,True):
                    with self.assertRaises(pocket.Refusal) as err:pocket.bound('fixture',None,mode)
                    self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
                bridge.assert_not_called()
    def test_ordinary_metadata_plan_preserved(self):
        with patch.object(pocket,'DB',self.db('ordinary')),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound('fixture',None,False),0)
            bridge.assert_called_once()
