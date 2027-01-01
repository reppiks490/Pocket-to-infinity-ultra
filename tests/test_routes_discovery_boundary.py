"""Typed route discovery and offline namespace do not dispatch malformed input."""
import contextlib,io,json,pathlib,tempfile,types,unittest
from unittest.mock import patch
import pocket
class RouteDiscoveryBoundary(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.app=pathlib.Path(t.name)/'app';self.app.mkdir()
    def run_routes(self,query,limit=10):
        a=types.SimpleNamespace(cmd='routes',query=query,limit=limit)
        with patch.object(pocket,'APP',self.app),patch.object(pocket,'parse',return_value=a),patch.object(pocket,'local_rows',return_value=[{'name':'ultra.fixture'}]) as local,patch.object(pocket,'mcp_call',return_value=[{'name':'fixture.remote'}]) as bridge,contextlib.redirect_stdout(io.StringIO()) as out:
            self.local=local;self.bridge=bridge
            status=pocket.main()
            return status,json.loads(out.getvalue())
    def test_malformed_inputs_refuse_before_any_surface(self):
        (self.app/'MCPLaunch.py').write_text('# inert')
        for query,limit,code in ((None,10,'INPUT_INVALID'),('x\x00y',10,'INPUT_INVALID'),('é'*2049,10,'INPUT_INVALID'),('\ud800',10,'INPUT_INVALID'),('fixture',True,'INVALID_LIMIT'),('fixture',0,'INVALID_LIMIT'),('fixture',501,'INVALID_LIMIT')):
            with self.subTest(query=repr(query)[:30],limit=limit):
                with self.assertRaises(pocket.Refusal) as e:self.run_routes(query,limit)
                self.assertEqual(e.exception.code,code);self.local.assert_not_called();self.bridge.assert_not_called()
    def test_offline_namespace_casefold_is_discovery_only(self):
        (self.app/'MCPLaunch.py').write_text('# inert')
        self.assertEqual(self.run_routes('ULTRA.fixture'),(0,[{'name':'ultra.fixture'}]));self.bridge.assert_not_called()
        self.assertEqual(self.run_routes('fixture'),(0,[{'name':'fixture.remote'}]));self.local.assert_not_called()
    def test_unavailable_bridge_not_silent_local_fallback(self):
        p=self.app/'MCPLaunch.py';p.mkdir()
        with self.assertRaises(pocket.Refusal) as e:self.run_routes('fixture')
        self.assertEqual(e.exception.code,'BRIDGE_UNAVAILABLE');self.local.assert_not_called();self.bridge.assert_not_called()
        p.rmdir();p.symlink_to(self.app/'missing')
        with self.assertRaises(pocket.Refusal) as e:self.run_routes('fixture')
        self.assertEqual(e.exception.code,'BRIDGE_UNAVAILABLE');self.local.assert_not_called();self.bridge.assert_not_called()
        p.unlink()
        self.assertEqual(self.run_routes(''),(0,[{'name':'ultra.fixture'}]))
