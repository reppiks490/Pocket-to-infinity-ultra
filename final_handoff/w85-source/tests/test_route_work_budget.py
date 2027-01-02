"""Route binding limits refuse before any mocked backend, even on plan."""
from contextlib import closing,redirect_stdout
import io,sqlite3,types,unittest
from unittest.mock import patch
import pocket,activation
import test_route_entrypoint_wire as fixtures
class RouteWorkBudget(unittest.TestCase):
    setUp=fixtures.EntrypointWire.setUp
    def invoke(self):
        return pocket.run_ref(types.SimpleNamespace(id='1',run=True,extra=[],arguments=None,timeout=1))
    def test_oversized_bound_row_refuses_before_backend(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('UPDATE invoke_registry SET blocker=?',('x'*4096,))
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'ROUTE_RESULT_BYTES',512,create=True),patch.object(activation,'inspect',return_value=None) as inspect,patch.object(activation,'smoke') as smoke,redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:self.invoke()
            self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
            inspect.assert_not_called();smoke.assert_not_called()
    def test_row_cap_exact_and_conflict_overflow(self):
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'ROUTE_RESULT_ROWS',1,create=True):
            self.assertEqual(len(pocket.route_rows('SELECT * FROM invoke_registry')),1)
            with closing(sqlite3.connect(self.db)) as c,c:c.execute('INSERT INTO invoke_registry SELECT * FROM invoke_registry')
            with self.assertRaises(pocket.Refusal) as err:pocket.route_rows('SELECT * FROM invoke_registry')
            self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
    def test_vm_cap_before_mocked_bridge(self):
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'ROUTE_VM_CALLBACKS',0,create=True),patch.object(pocket,'ROUTE_VM_INTERVAL',1,create=True),patch.object(pocket,'mcp_call',return_value={'status':'PLANNED'}) as bridge,redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.bound('fixture.one',None,False)
            self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
            bridge.assert_not_called()
