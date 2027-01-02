"""Bridge receives a name, so numeric fallback must not hide name collisions."""
from contextlib import closing,redirect_stdout
import io,sqlite3,unittest
from unittest.mock import patch
import pocket
import test_route_contracts as f
class BoundNameNamespace(unittest.TestCase):
    setUp=f.RouteContracts.setUp
    args=f.RouteContracts.args
    def test_direct_plan_execute_and_numeric_fallback_refuse(self):
        for kind in ('reference','tool','skill'):
            with self.subTest(kind=kind),closing(sqlite3.connect(self.db)) as c,c:
                c.execute('DELETE FROM records WHERE idx=21');c.execute('INSERT INTO records VALUES(21,?,?)',(kind,'bound.fixture'));c.commit()
                with patch.object(pocket,'DB',self.db),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'})as bridge,redirect_stdout(io.StringIO()):
                    for run in (False,True):
                        with self.assertRaises(pocket.Refusal)as err:pocket.bound('bound.fixture','{}',run)
                        self.assertEqual(err.exception.code,'NOT_FOUND')
                        selected=self.args([]);selected.id='1';selected.run=run
                        with self.assertRaises(pocket.Refusal)as err:pocket.run_ref(selected)
                        self.assertEqual(err.exception.code,'NOT_FOUND')
                    bridge.assert_not_called()
    def test_case_distinct_reference_and_exact_name_positive(self):
        with closing(sqlite3.connect(self.db))as c,c:
            c.executescript('ALTER TABLE records RENAME TO prior;CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT COLLATE NOCASE);INSERT INTO records SELECT * FROM prior;DROP TABLE prior;')
            c.execute("INSERT INTO records VALUES(21,'reference','BOUND.FIXTURE')")
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'})as bridge,redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(self.args([])),0);bridge.assert_called_once_with('pocket_execute',{'route':'bound.fixture','arguments':{},'mode':'plan'})
